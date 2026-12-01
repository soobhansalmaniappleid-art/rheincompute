"""HTTP smoke test of the built Next.js proxy, real FastAPI and PostgreSQL."""
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import signal
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen
from local_postgres import ROOT, port, postgres
from local_servers import ready, stop


server = ROOT / "frontend/.next/standalone/server.js"
if not server.is_file():
    raise SystemExit("Run npm run build in frontend/ first")

with postgres() as env, tempfile.TemporaryFile(mode="w+") as log:
    env.update(SESSION_COOKIE_SECURE="false", ADMIN_EMAIL="local-stack-admin@example.org",
               ADMIN_PASSWORD=secrets.token_urlsafe(32))
    subprocess.run([".venv/bin/alembic","upgrade","head"],cwd=ROOT/"backend",env=env,check=True)
    subprocess.run([".venv/bin/python","-m","app.core.create_admin"],cwd=ROOT/"backend",env=env,check=True)
    api_port,web_port = port(),port()
    while web_port == api_port:
        web_port = port()
    backend = subprocess.Popen([".venv/bin/uvicorn","app.main:app","--host","127.0.0.1","--port",str(api_port)],
        cwd=ROOT/"backend",env=env,stdout=log,stderr=log,start_new_session=True)
    frontend = None
    try:
        ready(f"http://127.0.0.1:{api_port}/health", backend)
        web_env=dict(env,PORT=str(web_port),HOSTNAME="127.0.0.1",NODE_ENV="production",
                     BACKEND_INTERNAL_URL=f"http://127.0.0.1:{api_port}")
        frontend=subprocess.Popen(["node",str(server)],cwd=server.parent,env=web_env,
                                  stdout=log,stderr=log,start_new_session=True)
        origin=f"http://127.0.0.1:{web_port}"
        ready(origin,frontend)
        opener=build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def request(path, payload=None, expected=200, *, client=None, method=None):
            headers={"content-type":"application/json","origin":origin}
            body=json.dumps(payload).encode() if payload is not None else None
            try:
                response=(client or opener).open(Request(origin+path,data=body,headers=headers,method=method),timeout=15)
            except HTTPError as error:
                assert error.code==expected, f"HTTP {error.code} for {path}"
                return json.loads(error.read())
            with response:
                assert response.status==expected
                return json.loads(response.read())
        lead=request("/api/v1/public/leads",{"company_name":"Local Stack Verification","business_email":"buyer@example.org",
            "country":"DE","model_name":"Qwen/Qwen3-8B","gpu_requirements":"Dedicated capacity",
            "monthly_usage":"Workload review required","context_length":4096,"residency":"EU requested"},expected=201)
        request("/api/v1/public/leads",{"requirements":"x"*(129*1024)},expected=413)
        request("/api/v1/admin/leads",expected=401)
        request("/api/v1/auth/login",{"email":env["ADMIN_EMAIL"],"password":env["ADMIN_PASSWORD"]})
        leads=request("/api/v1/admin/leads?limit=20&sort_by=created_at")
        assert any(row["id"]==lead["id"] and row["context_length"]==4096 for row in leads)
        request(f"/api/v1/admin/leads/{lead['id']}/activity",{"kind":"note","body":"Verified through the running Next.js proxy"},expected=201)
        overview=request("/api/v1/admin/overview")
        assert overview["pending_leads"]==1
        package_fields={"name":"Isolated Reviewed Operations","name_de":"Isolierter geprüfter Betrieb",
            "summary":"Isolated service catalog verification.","summary_de":"Isolierte Prüfung des Servicekatalogs.",
            "scope":"One test model and reviewed maintenance; no capacity promised.",
            "scope_de":"Ein Testmodell und geprüfte Wartung; keine Kapazitätszusage.","monthly_fee_eur":"100.00"}
        package=request("/api/v1/admin/service-packages",package_fields,expected=201)
        assert request("/api/v1/public/service-packages")==[]
        request(f"/api/v1/admin/service-packages/{package['id']}",{**package_fields,"status":"published","confirm":True},method="PATCH")
        assert request("/api/v1/public/service-packages")[0]["id"]==package["id"]
        # All prices below are isolated test fixtures, never customer/live data.
        customer=build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        request("/api/v1/auth/register",{"email":"buyer@example.org","password":secrets.token_urlsafe(32),
            "full_name":"Local Check Buyer","company_name":"Local Check Account","country":"DE"},expected=201,client=customer)
        converted=request(f"/api/v1/admin/leads/{lead['id']}/convert",{},expected=201)
        assert converted["owner_account_linked"]
        organization_id=converted["organization"]["id"]
        provider=request("/api/v1/admin/providers",{"name":"Isolated Verification Supplier","region":"DE"},expected=201)
        node=request("/api/v1/admin/nodes",{"organization_id":organization_id,"provider_id":provider["id"],
            "name":"Registered test node; no hardware","region":"DE","gpu_model":"Test fixture",
            "gpu_count":1},expected=201)
        registration=request(f"/api/v1/admin/nodes/{node['id']}/agent-enrollments",{"confirm":True},expected=201)
        from datetime import datetime,timezone
        from uuid import uuid4
        registration_body=json.dumps({"registration_id":str(uuid4()),"agent_version":"0.2.0"}).encode()
        with urlopen(Request(f"http://127.0.0.1:{api_port}/api/v1/agent/enroll",data=registration_body,
            headers={"content-type":"application/json","authorization":"Bearer "+registration["secret"]}),timeout=15) as response:
            assert response.status==201
            credential=json.loads(response.read())
        sample_id=str(uuid4())
        agent_body=json.dumps({"agent_version":"0.2.0","inventory":{"operating_system":"Isolated test fixture"},
            "samples":[{"sample_id":sample_id,"observed_at":datetime.now(timezone.utc).isoformat(),"cpu_pct":12,"ram_pct":25,"disk_pct":40,"gpus":[]}]}).encode()
        # Production Caddy sends the machine protocol directly to FastAPI. The
        # same receiver is exercised here over a private loopback connection.
        with urlopen(Request(f"http://127.0.0.1:{api_port}/api/v1/agent/telemetry",data=agent_body,
            headers={"content-type":"application/json","authorization":"Bearer "+credential["secret"]}),timeout=15) as response:
            assert response.status==202
            assert json.loads(response.read())["accepted_sample_ids"]==[sample_id]
        command=request("/api/v1/customer/command-center",client=customer)
        received=next(item for item in command["nodes"] if item["id"]==node["id"])
        assert received["telemetry"]["metrics"]["cpu_pct"]==12 and received["status"]=="provisioning"
        detail=request(f"/api/v1/customer/nodes/{node['id']}",client=customer)
        assert detail["lifecycle_status"]=="online" and detail["last_health_check_at"] is None
        request(f"/api/v1/admin/nodes/{node['id']}/events",client=customer,expected=403)
        events=request(f"/api/v1/customer/nodes/{node['id']}/events",client=customer)
        assert any(item["kind"]=="heartbeat" for item in events)
        owned=request("/api/v1/admin/nodes",{"organization_id":organization_id,"name":"Customer-owned test fixture",
            "region":"DE-office","ownership_type":"customer_owned","gpu_model":"Declared test GPU","gpu_count":1},expected=201)
        assert owned["provider_id"] is None
        request(f"/api/v1/admin/nodes/{owned['id']}/lifecycle",{"state":"retired","reason":"Isolated inventory test completed","confirm":True})
        request("/api/v1/admin/contracts",{"organization_id":organization_id,"managed_monthly_eur":"100.00",
            "starts_on":"2026-01-01","support_scope":"Isolated test service agreement"},expected=201)
        for category,amount in (("gpu","650.00"),("storage","30.00"),("network","10.00")):
            request("/api/v1/admin/provider-charges",{"node_id":node["id"],"period":"2026-11","category":category,
                "amount_eur":amount,"external_reference":"check-line-"+category,
                "description":"Isolated fixture " + category},expected=201)
        draft=request("/api/v1/admin/billing",{"organization_id":organization_id,"period":"2026-11",
            "setup_eur":"20.00"},expected=201)
        assert draft["total_eur"]=="810.00"
        assert request("/api/v1/customer/billing",client=customer)==[]
        request(f"/api/v1/admin/billing/{draft['id']}",{"status":"issued","confirm":True},method="PATCH",client=customer,expected=403)
        request(f"/api/v1/admin/billing/{draft['id']}/draft",{"setup_eur":"25.00","confirm":True},method="PATCH")
        issued=request(f"/api/v1/admin/billing/{draft['id']}",{"status":"issued","confirm":True},method="PATCH")
        assert issued["total_eur"]=="815.00" and issued["provider_breakdown_eur"]["storage"]=="30.00"
        assert request("/api/v1/customer/billing",client=customer)==[issued]
        schema=request("/api/openapi.json")
        assert "/api/v1/admin/jobs" in schema["paths"]
        request("/api/v1/auth/logout",{})
        request("/api/v1/admin/leads",expected=401)
        print("HTTP stack check passed: quote conversion, published catalog, node/agent enrollment, scoped telemetry command center, billing, customer permissions, OpenAPI and sessions.")
    finally:
        if frontend: stop(frontend)
        stop(backend)
