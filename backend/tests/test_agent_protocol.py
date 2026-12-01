from datetime import timedelta
from pathlib import Path
import importlib.util
from uuid import UUID,uuid4
from fastapi.testclient import TestClient
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from app.core.models import NodeAgentCredential,NodeAgentSample,NodeEnrollmentToken,NodeEvent,now
from app.main import app
from tests.helpers import post,seed_node


def issue(admin,node_id):
    response=post(admin,f"/admin/nodes/{node_id}/agent-enrollments",{"confirm":True})
    assert response.status_code==201,response.text
    return response.json()


def register(agent,token,registration_id):
    return agent.post("/api/v1/agent/enroll",json={"registration_id":registration_id,"agent_version":"0.2.0"},headers={"authorization":"Bearer "+token})


def test_short_registration_is_revocable_retryable_and_one_attempt_only(database,administrator):
    admin,_=administrator
    with TestClient(app,base_url="https://testserver") as customer,TestClient(app,base_url="https://testserver") as agent:
        _,node_id,_=seed_node(database,customer)
        first=issue(admin,node_id);second=issue(admin,node_id)
        registration_id=str(uuid4())
        assert register(agent,first["secret"],registration_id).status_code==401
        accepted=register(agent,second["secret"],registration_id)
        assert accepted.status_code==201,accepted.text
        repeated=register(agent,second["secret"],registration_id)
        assert repeated.json()==accepted.json()
        assert register(agent,second["secret"],str(uuid4())).status_code==409
        assert agent.post("/api/v1/agent/heartbeat",json={"agent_version":"0.2.0"}).status_code==401
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            assert db.scalar(select(func.count(NodeAgentCredential.id)).where(NodeAgentCredential.node_id==node_id))==1
            enrollment=db.get(NodeEnrollmentToken,UUID(second["id"]))
            assert enrollment.token_hash!=second["secret"] and enrollment.consumed_at is not None
        revoked=post(admin,f"/admin/nodes/{node_id}/agent-credentials/{accepted.json()['credential_id']}/revoke",{"confirm":True})
        assert revoked.status_code==200
        assert register(agent,second["secret"],registration_id).status_code==409
        expired=issue(admin,node_id)
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            db.get(NodeEnrollmentToken,UUID(expired["id"])).expires_at=now()-timedelta(seconds=1);db.commit()
        assert register(agent,expired["secret"],str(uuid4())).status_code==401


def test_buffered_samples_preserve_observation_time_and_deduplicate_retries(database,administrator):
    admin,_=administrator
    with TestClient(app,base_url="https://testserver") as customer,TestClient(app,base_url="https://testserver") as agent:
        _,node_id,_=seed_node(database,customer)
        enrollment=issue(admin,node_id)
        key=register(agent,enrollment["secret"],str(uuid4())).json()
        headers={"authorization":"Bearer "+key["secret"]}
        older={"sample_id":str(uuid4()),"observed_at":(now()-timedelta(hours=2)).isoformat(),"cpu_pct":12,"gpus":[]}
        newer={"sample_id":str(uuid4()),"observed_at":now().isoformat(),"cpu_pct":None,"gpus":[]}
        body={"agent_version":"0.2.0","inventory":{"operating_system":"Ubuntu 24.04","docker_service":"unknown"},"samples":[newer,older],"dropped_samples":4}
        response=agent.post("/api/v1/agent/telemetry",json=body,headers=headers)
        assert response.status_code==202,response.text
        assert set(response.json()["accepted_sample_ids"])=={older["sample_id"],newer["sample_id"]}
        info=customer.get(f"/api/v1/customer/nodes/{node_id}").json()
        assert info["telemetry"]["metrics"]["cpu_pct"] is None
        assert info["hardware_inventory"]["operating_system"]=="Ubuntu 24.04"
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            db.get(NodeAgentCredential,UUID(key["credential_id"])).last_used_at=now()-timedelta(seconds=20);db.commit()
        assert agent.post("/api/v1/agent/telemetry",json=body,headers=headers).status_code==202
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            assert db.scalar(select(func.count(NodeAgentSample.id)).where(NodeAgentSample.node_id==node_id))==2
            assert db.scalar(select(func.count(NodeEvent.id)).where(NodeEvent.node_id==node_id,NodeEvent.kind=="telemetry_loss"))==1
            db.get(NodeAgentCredential,UUID(key["credential_id"])).last_used_at=now()-timedelta(seconds=20);db.commit()
        assert agent.post("/api/v1/agent/telemetry",json={**body,"samples":[{**newer,"cpu_pct":90}]},headers=headers).status_code==409
        assert agent.post("/api/v1/agent/telemetry",json={**body,"command":"rm -rf /"},headers=headers).status_code==422
        assert agent.post("/api/v1/agent/telemetry",json={**body,"inventory":{"private_key":"not-accepted"}},headers=headers).status_code==422
        assert agent.post("/api/v1/agent/telemetry",json={**body,"samples":[{**older,"observed_at":(now()-timedelta(days=8)).isoformat()}]},headers=headers).status_code==422


def agent_module(name):
    source=Path(__file__).resolve().parents[2]/"infrastructure/agent"/(name+".py")
    spec=importlib.util.spec_from_file_location("agent_check_"+name,source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def test_local_journal_survives_disconnect_restart_and_rejects_bad_acknowledgements(tmp_path):
    journal_module=agent_module("journal");collector=agent_module("collector")
    sample={"sample_id":str(uuid4()),"observed_at":now().isoformat(),"cpu_pct":None,"gpus":[]}
    journal=journal_module.Journal(tmp_path/"queue.sqlite3");journal.add(sample);journal.close()
    journal=journal_module.Journal(tmp_path/"queue.sqlite3")
    assert journal.pending()==[sample]
    def unavailable(*args):raise OSError("Controlled connection outage")
    try:collector.deliver({"control_plane_url":"https://control.example.org"},journal,"private",{},unavailable,"0.2.0");assert False
    except OSError:pass
    assert journal.pending()==[sample]
    try:collector.deliver({"control_plane_url":"https://control.example.org"},journal,"private",{},lambda *args:{"accepted_sample_ids":[str(uuid4())]},"0.2.0");assert False
    except ValueError:pass
    assert journal.pending()==[sample]
    collector.deliver({"control_plane_url":"https://control.example.org"},journal,"private",{},lambda *args:{"accepted_sample_ids":[sample["sample_id"]]},"0.2.0")
    assert journal.pending()==[];journal.close()


def test_journal_limits_report_loss_instead_of_silently_dropping_samples(tmp_path,capsys):
    journal=agent_module("journal").Journal(tmp_path/"bounded.sqlite3",max_bytes=256)
    journal.add({"sample_id":str(uuid4()),"observed_at":(now()-timedelta(days=8)).isoformat(),"gpus":[]})
    journal.add({"sample_id":str(uuid4()),"observed_at":now().isoformat(),"extra":"x"*300})
    assert journal.dropped()==2 and journal.pending()==[]
    assert "loss count retained" in capsys.readouterr().out
    journal.close()


def test_agent_registration_cache_recovers_a_lost_response_and_uses_approved_replacement(tmp_path,monkeypatch):
    import json
    transport=agent_module("transport")
    values={"control_plane_url":"https://control.example.org","token":"rcenroll_"+"a"*64}
    attempts=[]
    def exchange(origin,path,token,payload):
        attempts.append((token,payload["registration_id"]))
        if len(attempts)==1:raise OSError("Controlled lost registration response")
        return {"secret":"rcagent_"+token[-64:],"expires_at":(now()+timedelta(days=90)).isoformat(),"node_id":str(uuid4())}
    monkeypatch.setattr(transport,"request",exchange)
    try:transport.credential(values,tmp_path);assert False
    except OSError:pass
    accepted=transport.credential(values,tmp_path)
    assert attempts[0]==attempts[1]
    assert transport.credential(values,tmp_path)==accepted and len(attempts)==2
    assert (tmp_path/"credential.json").stat().st_mode&0o077==0
    replacement=transport.credential({**values,"token":"rcenroll_"+"b"*64},tmp_path)
    assert replacement!=accepted and attempts[-1][1]!=attempts[0][1]
    assert "rcenroll_" not in (tmp_path/"credential.json").read_text()
