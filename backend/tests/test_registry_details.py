from datetime import timedelta
from uuid import UUID
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.core.models import NodeAgentCredential,now
from app.main import app
from tests.helpers import post,patch,seed_node


def test_customer_hardware_registry_details_and_lifecycle_guards(database,administrator):
    admin,_=administrator
    with TestClient(app,base_url="https://testserver") as owner,TestClient(app,base_url="https://testserver") as outsider:
        organization_id,_,_=seed_node(database,owner)
        other_id,_,_=seed_node(database,outsider)
        payload={"organization_id":str(organization_id),"name":"Existing customer GPU","region":"DE-office",
            "ownership_type":"customer_owned","gpu_model":"Customer reported GPU","gpu_count":1,"vram_gb":24}
        created=post(admin,"/admin/nodes",payload)
        assert created.status_code==201,created.text
        node_id=created.json()["id"]
        assert created.json()["provider_id"] is None and created.json()["lifecycle_status"]=="pending"
        assert post(admin,"/admin/nodes",{**payload,"ownership_type":"external_provider"}).status_code==422
        assert post(admin,"/admin/nodes",{**payload,"hourly_cost_eur":"1.00"}).status_code==422
        assert owner.get(f"/api/v1/customer/nodes?organization_id={other_id}").json()==[]
        detail=owner.get(f"/api/v1/customer/nodes/{node_id}")
        assert detail.status_code==200,detail.text
        assert detail.json()["provider_name"] is None and detail.json()["cost"]["confirmed_provider_cost_eur"] is None
        assert detail.json()["hardware_inventory"]=={} and detail.json()["telemetry"] is None
        for suffix in ("","/metrics","/events","/logs","/audit"):
            assert outsider.get(f"/api/v1/customer/nodes/{node_id}{suffix}").status_code==404
            assert owner.get(f"/api/v1/admin/nodes/{node_id}{suffix}").status_code==403
        assert owner.get(f"/api/v1/customer/nodes/{node_id}/metrics?hours=999").status_code==422
        assert post(owner,f"/admin/nodes/{node_id}/lifecycle",{"state":"retired","reason":"Confirmed retirement","confirm":True}).status_code==403
        assert post(admin,f"/admin/nodes/{node_id}/lifecycle",{"state":"online","reason":"Cannot invent a heartbeat","confirm":True}).status_code==409
        maintenance=post(admin,f"/admin/nodes/{node_id}/lifecycle",{"state":"maintenance","reason":"Reviewed access window","confirm":True})
        assert maintenance.status_code==200 and maintenance.json()["status"]=="provisioning"
        blocked=post(admin,f"/admin/nodes/{node_id}/prepare",{"confirm":True})
        assert blocked.status_code==409 and "lifecycle" in blocked.text.lower()
        assert post(admin,f"/admin/nodes/{node_id}/lifecycle",{"state":"retired","reason":"No workloads or credentials remain","confirm":True}).status_code==200
        assert patch(admin,f"/admin/nodes/{node_id}",{**payload,"confirm":True}).status_code==409
        assert post(admin,f"/admin/nodes/{node_id}/agent-credentials",{"confirm":True}).status_code==409
        events=owner.get(f"/api/v1/customer/nodes/{node_id}/events").json()
        assert {row["kind"] for row in events}=={"registered","lifecycle"}
        assert len(owner.get(f"/api/v1/customer/nodes/{node_id}/audit").json())>=3


def test_heartbeat_lifecycle_is_separate_from_model_health_and_preserves_maintenance(database,administrator):
    admin,_=administrator
    with TestClient(app,base_url="https://testserver") as owner:
        organization_id,_,_=seed_node(database,owner)
        node=post(admin,"/admin/nodes",{"organization_id":str(organization_id),"name":"Agent host","region":"EU-office",
            "ownership_type":"customer_provided","gpu_model":"Declared GPU","gpu_count":1}).json()
        enrollment=post(admin,f"/admin/nodes/{node['id']}/agent-credentials",{"confirm":True}).json()
        body={"observed_at":now().isoformat(),"cpu_pct":None,"ram_pct":20,"disk_pct":30,"gpus":[]}
        headers={"authorization":"Bearer "+enrollment["secret"]}
        with TestClient(app,base_url="https://testserver") as agent:
            assert agent.post("/api/v1/agents/telemetry",json=body,headers=headers).status_code==202
            info=owner.get(f"/api/v1/customer/nodes/{node['id']}").json()
            assert info["lifecycle_status"]=="online" and info["status"]=="provisioning"
            assert info["last_health_check_at"] is None
            assert post(admin,f"/admin/nodes/{node['id']}/lifecycle",{"state":"retired","reason":"Cannot retire an enrolled agent","confirm":True}).status_code==409
            assert post(admin,f"/admin/nodes/{node['id']}/lifecycle",{"state":"maintenance","reason":"Explicit administrator maintenance","confirm":True}).status_code==200
            with Session(bind=database,join_transaction_mode="create_savepoint") as db:
                db.get(NodeAgentCredential,UUID(enrollment["id"])).last_used_at=now()-timedelta(seconds=20);db.commit()
            assert agent.post("/api/v1/agents/telemetry",json={**body,"observed_at":now().isoformat()},headers=headers).status_code==202
            assert owner.get(f"/api/v1/customer/nodes/{node['id']}").json()["lifecycle_status"]=="maintenance"
            assert post(admin,f"/admin/nodes/{node['id']}/lifecycle",{"state":"failed","reason":"Hardware requires separate verification","confirm":True}).status_code==200
            with Session(bind=database,join_transaction_mode="create_savepoint") as db:
                db.get(NodeAgentCredential,UUID(enrollment["id"])).last_used_at=now()-timedelta(seconds=20);db.commit()
            assert agent.post("/api/v1/agents/telemetry",json={**body,"observed_at":now().isoformat()},headers=headers).status_code==202
            assert owner.get(f"/api/v1/customer/nodes/{node['id']}").json()["lifecycle_status"]=="failed"
