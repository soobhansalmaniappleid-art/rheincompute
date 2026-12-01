"""Restore a disposable custom-format database dump into a separate empty server.

Only generated test data is used. This does not verify age encryption, off-host
transport, a production backup archive or restoration of external secret files.
"""
import subprocess
from local_postgres import ROOT, postgres

fixture = r'''
import os
from decimal import Decimal
from uuid import UUID
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session
from app.core.models import Invoice, Organization

organization_id = UUID("8eae25e0-578e-40b3-ae9e-667cb636b489")
invoice_id = UUID("d86ab657-2e0b-416c-b437-2c53aa136c13")
lines = [{"category":"gpu", "amount_eur":"650.00", "description":"Isolated restore fixture",
          "external_reference":"restore-check-001"}]
with Session(create_engine(os.environ["DATABASE_URL"])) as db:
    if os.environ["RESTORE_CHECK_PHASE"] == "seed":
        db.add(Organization(id=organization_id, name="Isolated recovery check", country="DE"))
        db.flush()
        db.add(Invoice(id=invoice_id, organization_id=organization_id, period="2026-11",
                       provider_cost_eur=Decimal("650.00"), managed_service_eur=Decimal("100.00"),
                       provider_lines=lines, status="issued"))
        db.commit()
    else:
        invoice = db.get(Invoice, invoice_id)
        assert invoice is not None and invoice.status == "issued"
        assert invoice.organization_id == organization_id and invoice.provider_lines == lines
        assert invoice.provider_cost_eur == Decimal("650.00")
        assert invoice.managed_service_eur == Decimal("100.00")
        assert db.get(Organization, organization_id).name == "Isolated recovery check"
        assert db.scalar(text("SELECT version_num FROM alembic_version")) == "0016_agent_registration"
'''

with postgres() as source, postgres() as target:
    subprocess.run([".venv/bin/alembic", "upgrade", "head"], cwd=ROOT/"backend", env=source, check=True)
    subprocess.run([".venv/bin/python", "-c", fixture], cwd=ROOT/"backend",
                   env=dict(source, RESTORE_CHECK_PHASE="seed"), check=True)
    dump = subprocess.run(["docker", "exec", source["RHEINCOMPUTE_CHECK_CONTAINER"],
        "pg_dump", "-U", "postgres", "-d", "rheincompute_test", "-Fc"], check=True, stdout=subprocess.PIPE)
    subprocess.run(["docker", "exec", "-i", target["RHEINCOMPUTE_CHECK_CONTAINER"],
        "pg_restore", "-U", "postgres", "-d", "rheincompute_test", "--no-owner", "--no-acl",
        "--exit-on-error", "--single-transaction"], input=dump.stdout, check=True)
    subprocess.run([".venv/bin/python", "-c", fixture], cwd=ROOT/"backend",
                   env=dict(target, RESTORE_CHECK_PHASE="verify"), check=True)
    subprocess.run([".venv/bin/alembic", "check"], cwd=ROOT/"backend", env=target, check=True)
    print("Disposable restore passed: separate PostgreSQL server, invoice snapshot, organization ownership and schema verified. Encryption/off-host recovery unverified.")
