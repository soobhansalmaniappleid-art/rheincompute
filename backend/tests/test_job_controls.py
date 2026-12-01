import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.models import Deployment, DeploymentJob, GpuNode, now
from app.deployments import queue
from app.infrastructure import preparation
from app.main import app
from tests.helpers import post, register_node, reviewed_secrets, seed_node
from worker import actions, deploy


def test_confirmed_retry_chain_is_bounded_and_preserves_failure_history(database, administrator, monkeypatch, tmp_path):
    admin, actor_id = administrator
    with TestClient(app, base_url="https://testserver") as owner:
        _, node_id, deployment_id = seed_node(database, owner)
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            target=db.get(Deployment,deployment_id);target.status="failed"
            node=db.get(GpuNode,node_id);node.private_address="10.0.0.8";node.ssh_user="operator"
            original=DeploymentJob(deployment_id=deployment_id,requested_by=actor_id,status="failed",phase="failed",error="Controlled previous failure")
            db.add(original);db.commit();original_id=original.id
        monkeypatch.setattr(queue,"node_secrets",reviewed_secrets)
        monkeypatch.setattr(deploy,"SessionLocal",sessionmaker(bind=database,join_transaction_mode="create_savepoint",expire_on_commit=False))
        monkeypatch.setattr(deploy,"PLAYBOOK",tmp_path/"missing-playbook.yml")
        second=post(admin,f"/admin/jobs/{original_id}/retry",{"confirm":True,"request_id":str(uuid4())})
        assert second.status_code==202 and second.json()["attempt"]==2
        job_id=deploy.claim_job();deploy.run_job(job_id)
        third=post(admin,f"/admin/jobs/{second.json()['id']}/retry",{"confirm":True,"request_id":str(uuid4())})
        assert third.status_code==202 and third.json()["attempt"]==3
        job_id=deploy.claim_job();deploy.run_job(job_id)
        assert post(admin,f"/admin/jobs/{third.json()['id']}/retry",{"confirm":True}).status_code==409
        assert post(admin,f"/admin/jobs/{original_id}/retry",{"confirm":True}).status_code==409
        jobs=admin.get("/api/v1/admin/jobs?status_filter=failed").json()
        assert len(jobs)==3 and all(item["status"]=="failed" for item in jobs)
        assert owner.get(f"/api/v1/customer/deployments/{deployment_id}").json()["status"]=="failed"


def test_interrupted_job_is_degraded_and_needs_review(database, administrator, monkeypatch):
    admin,actor_id=administrator
    with TestClient(app,base_url="https://testserver") as owner:
        _,_,deployment_id=seed_node(database,owner)
        with Session(bind=database,join_transaction_mode="create_savepoint") as db:
            job=DeploymentJob(deployment_id=deployment_id,requested_by=actor_id,status="running",started_at=now()-timedelta(hours=3))
            db.add(job);db.commit();job_id=job.id
        monkeypatch.setattr(deploy,"SessionLocal",sessionmaker(bind=database,join_transaction_mode="create_savepoint",expire_on_commit=False))
        deploy.recover_interrupted_jobs()
        assert admin.get("/api/v1/admin/jobs").json()[0]["status"]=="verification_required"
        assert owner.get(f"/api/v1/customer/deployments/{deployment_id}").json()["status"]=="degraded"
        assert post(admin,f"/admin/jobs/{job_id}/retry",{"confirm":True}).status_code==409


def test_host_preparation_requires_reviewed_configuration_and_does_not_claim_inference(database, administrator, monkeypatch, tmp_path):
    admin,_=administrator
    with TestClient(app,base_url="https://testserver") as owner:
        organization_id,_,_=seed_node(database,owner)
        provider=post(admin,"/admin/providers",{"name":"Host Prep Supplier","region":"DE"}).json()
        node=register_node(admin,organization_id,provider["id"])
        plan=post(admin,"/admin/deployments",{"organization_id":str(organization_id),"node_id":node["id"],
            "model_id":"Qwen/Qwen3-8B","served_name":"customer-model"})
        assert plan.status_code==201
        monkeypatch.setattr(preparation,"SECRET_ROOT",tmp_path)
        assert post(admin,f"/admin/nodes/{node['id']}/prepare",{"confirm":True}).status_code==409
        wg=tmp_path/"node.wg.conf";wg.write_text("# Controlled test fixture; not a real WireGuard configuration")
        config={"docker_engine_version":"5:28.5.1-1~ubuntu.24.04~noble","containerd_version":"1.7.28-1",
            "compose_plugin_version":"2.39.4-1~ubuntu.24.04~noble","buildx_plugin_version":"0.29.0-1~ubuntu.24.04~noble",
            "nvidia_container_toolkit_version":"1.17.8-1","cuda_probe_image":"nvidia/cuda@sha256:"+"b"*64,
            "wireguard_config_file":str(wg),"admin_ssh_cidr":"10.0.0.1/32","management_wireguard_ip":"10.0.0.1",
            "wireguard_port":51820,"confirm_firewall":True}
        (tmp_path/f"{node['id']}.host.json").write_text(json.dumps(config))
        queued=post(admin,f"/admin/nodes/{node['id']}/prepare",{"confirm":True})
        assert queued.status_code==202,queued.text
        monkeypatch.setattr(actions,"SessionLocal",sessionmaker(bind=database,join_transaction_mode="create_savepoint",expire_on_commit=False))
        for name,filename in (("PLAYBOOK","node-action.yml"),("SSH_KEY","test-key"),("KNOWN_HOSTS","test-hosts")):
            path=tmp_path/filename;path.write_text("Controlled test fixture");monkeypatch.setattr(actions,name,path)
        (tmp_path/"prepare-server.yml").write_text("Controlled playbook fixture")
        commands=[]
        def execute(command,**kwargs):
            commands.append(command)
            assert command[3].endswith("prepare-server.yml")
            variables=json.loads(Path(command[-1][1:]).read_text())
            assert variables["docker_engine_version"]==config["docker_engine_version"]
            return SimpleNamespace(returncode=0)
        monkeypatch.setattr(actions.subprocess,"run",execute)
        job_id=actions.claim_action();actions.run_action(job_id)
        assert commands
        detail=owner.get(f"/api/v1/customer/infrastructure/{node['id']}").json()
        assert detail["status"]=="ready" and detail["api_base_url"] is None
        history=admin.get(f"/api/v1/admin/deployments/{plan.json()['id']}/transitions").json()
        assert {"provisioning","preparing","pending"} <= {row["state"] for row in history}
        assert owner.get(f"/api/v1/customer/deployments/{plan.json()['id']}").json()["status"]=="pending"
