from datetime import timedelta
from uuid import UUID
import importlib.util
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.models import NodeAgentCredential, NodeAgentSample, now
from app.infrastructure.gateway import hash_key
from app.main import app
from tests.helpers import post, seed_node


def test_agent_enrollment_ingestion_revocation_and_tenant_visibility(database,administrator):
    admin,_=administrator
    with TestClient(app,base_url="https://testserver") as owner,TestClient(app,base_url="https://testserver") as outsider:
        organization_id,node_id,_=seed_node(database,owner)
        seed_node(database,outsider)
        path=f"/admin/nodes/{node_id}/agent-credentials"
        assert post(owner,path,{"confirm":True}).status_code==403
        enrolled=post(admin,path,{"confirm":True})
        assert enrolled.status_code==201,enrolled.text
        token=enrolled.json()["secret"]
        assert post(admin,path,{"confirm":True}).status_code==409
        assert token not in admin.get("/api/v1"+path).text
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            stored=db.get(NodeAgentCredential,UUID(enrolled.json()["id"]))
            assert stored.token_hash==hash_key(token) and stored.token_hash!=token
        payload={"observed_at":now().isoformat(),"cpu_pct":13.5,"ram_pct":24,"disk_pct":31,"gpus":[]}
        headers={"authorization":"Bearer "+token}
        # Machine authentication deliberately needs no browser session or CSRF marker.
        with TestClient(app,base_url="https://testserver") as agent:
            assert agent.post("/api/v1/agents/telemetry",json=payload).status_code==401
            assert agent.post("/api/v1/agents/telemetry",json={**payload,"node_id":str(node_id)},headers=headers).status_code==422
            assert agent.post("/api/v1/agents/telemetry",json={**payload,"cpu_pct":101},headers=headers).status_code==422
            assert agent.post("/api/v1/agents/telemetry",json={**payload,"observed_at":(now()+timedelta(hours=1)).isoformat()},headers=headers).status_code==422
            accepted=agent.post("/api/v1/agents/telemetry",json=payload,headers=headers)
            assert accepted.status_code==202,accepted.text
            assert agent.post("/api/v1/agents/telemetry",json=payload,headers=headers).status_code==429
            assert agent.post("/api/v1/agents/telemetry",json={"extra":"x"*32768},headers=headers).status_code==413
            assert owner.get("/api/v1/customer/command-center").json()["nodes"][0]["telemetry"]["metrics"]["cpu_pct"]==13.5
            outsiders=outsider.get("/api/v1/customer/command-center").json()["nodes"]
            assert all(item["id"]!=str(node_id) and item["telemetry"] is None for item in outsiders)
            with Session(bind=database,join_transaction_mode="create_savepoint") as db:
                sample=db.scalar(select(NodeAgentSample).where(NodeAgentSample.node_id==node_id))
                assert sample.organization_id==organization_id
                sample.recorded_at=now()-timedelta(minutes=4);sample.observed_at=now()-timedelta(minutes=4);db.commit()
            assert owner.get("/api/v1/customer/command-center").json()["nodes"][0]["telemetry"]["stale"]
            assert post(admin,path+f"/{enrolled.json()['id']}/revoke",{"confirm":True}).status_code==200
            assert agent.post("/api/v1/agents/telemetry",json=payload,headers=headers).status_code==401
            assert post(admin,path,{"confirm":True}).status_code==201


def test_collector_reports_unavailable_gpu_fields_without_fabrication(monkeypatch,tmp_path):
    source=Path(__file__).resolve().parents[2]/"infrastructure/agent/collector.py"
    spec=importlib.util.spec_from_file_location("rhein_agent_test",source)
    collector=importlib.util.module_from_spec(spec);spec.loader.exec_module(collector)
    monkeypatch.setattr(collector.subprocess,"run",lambda *args,**kwargs:SimpleNamespace(stdout='0, NVIDIA test, 12, 1000, 24000, [N/A], 80\n'))
    sample=collector.gpu_samples()[0]
    assert sample["utilization_pct"]==12 and sample["temperature_c"] is None
    def unavailable(*args,**kwargs):raise FileNotFoundError()
    monkeypatch.setattr(collector.subprocess,"run",unavailable)
    assert collector.gpu_samples()==[]
    config=tmp_path/"private.agent.json"
    config.write_text('{"control_plane_url":"http://example.org","token":"rcagent_test"}')
    config.chmod(0o600)
    try:collector.config(config);assert False,"Plain HTTP must be rejected"
    except ValueError:pass
