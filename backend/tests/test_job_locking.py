import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from sqlalchemy import create_engine, delete
from sqlalchemy.orm import Session, sessionmaker

from app.core.models import Deployment, DeploymentEvent, DeploymentJob, DeploymentTransition, GpuNode, Organization, Provider, User
from worker import deploy


def test_two_workers_cannot_claim_the_same_job(database, monkeypatch):
    # Separate committed connections are necessary to exercise PostgreSQL row locks.
    engine=create_engine(os.environ["TEST_DATABASE_URL"])
    with Session(engine,expire_on_commit=False) as db:
        user=User(email=f"worker-lock-{uuid4().hex}@example.org",full_name="Test Worker",password_hash="unused")
        organization=Organization(name="Lock Test Organization",country="DE")
        supplier=Provider(name="Lock Supplier "+uuid4().hex,region="DE")
        db.add_all([user,organization,supplier]);db.flush()
        node=GpuNode(organization_id=organization.id,provider_id=supplier.id,name="Lock Test GPU",region="DE",gpu_model="NVIDIA GPU",gpu_count=1)
        db.add(node);db.flush()
        target=Deployment(organization_id=organization.id,node_id=node.id,model_id="Qwen/Qwen3-8B",served_name="customer-model")
        db.add(target);db.flush()
        job=DeploymentJob(deployment_id=target.id,requested_by=user.id)
        db.add(job);db.commit()
        job_id,target_id,node_id,organization_id,supplier_id,user_id=job.id,target.id,node.id,organization.id,supplier.id,user.id
    try:
        monkeypatch.setattr(deploy,"SessionLocal",sessionmaker(engine,expire_on_commit=False))
        barrier=Barrier(2)
        def claim():
            barrier.wait(timeout=5)
            return deploy.claim_job()
        with ThreadPoolExecutor(max_workers=2) as workers:
            results=list(workers.map(lambda _:claim(),range(2)))
        assert results.count(job_id)==1 and results.count(None)==1
    finally:
        with engine.begin() as connection:
            for model,column,value in (
                (DeploymentEvent,DeploymentEvent.job_id,job_id),
                (DeploymentTransition,DeploymentTransition.deployment_id,target_id),
                (DeploymentJob,DeploymentJob.id,job_id),(Deployment,Deployment.id,target_id),
                (GpuNode,GpuNode.id,node_id),(Organization,Organization.id,organization_id),
                (Provider,Provider.id,supplier_id),(User,User.id,user_id),
            ):
                connection.execute(delete(model).where(column==value))
        engine.dispose()
