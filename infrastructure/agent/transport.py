"""TLS transport and protected registration retry state."""
from datetime import datetime,timezone
import hashlib,json,os,tempfile
from pathlib import Path
from uuid import uuid4
from urllib.request import Request,HTTPRedirectHandler,HTTPSHandler,ProxyHandler,build_opener

VERSION="0.2.0"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None


def atomic_json(path,data):
    path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    descriptor,temporary=tempfile.mkstemp(dir=path.parent,prefix=".agent-")
    try:
        with os.fdopen(descriptor,"w") as target:
            json.dump(data,target);target.flush();os.fsync(target.fileno())
        os.replace(temporary,path)
    finally:
        if os.path.exists(temporary):os.unlink(temporary)


def request(origin,path,token,payload):
    body=json.dumps(payload).encode()
    if len(body)>32768:raise ValueError("Agent request exceeds protocol limit")
    call=Request(origin.rstrip("/")+path,data=body,method="POST",headers={"Content-Type":"application/json","Authorization":"Bearer "+token})
    with build_opener(ProxyHandler({}),HTTPSHandler(),NoRedirect()).open(call,timeout=15) as response:
        raw=response.read(32769)
        if len(raw)>32768:raise ValueError("Agent response exceeds protocol limit")
        return json.loads(raw)


def credential(values,state_directory):
    if values["token"].startswith("rcagent_"):return values["token"]
    cache=Path(state_directory)/"credential.json"
    enrollment_hash=hashlib.sha256(values["token"].encode()).hexdigest()
    if cache.exists():
        from stat import S_IMODE
        if S_IMODE(cache.stat().st_mode)&0o077:raise ValueError("Credential cache must have mode 0600")
        item=json.loads(cache.read_text())
        if item.get("enrollment_hash")==enrollment_hash:
            if datetime.fromisoformat(item["expires_at"])<=datetime.now(timezone.utc):raise ValueError("Agent credential expired; request approved replacement enrollment")
            return item["secret"]
    registration=Path(state_directory)/"registration.json"
    if not registration.exists() or json.loads(registration.read_text()).get("enrollment_hash")!=enrollment_hash:
        atomic_json(registration,{"registration_id":str(uuid4()),"enrollment_hash":enrollment_hash})
    attempt=json.loads(registration.read_text())
    item=request(values["control_plane_url"],"/api/v1/agent/enroll",values["token"],{"registration_id":attempt["registration_id"],"agent_version":VERSION})
    if not isinstance(item.get("secret"),str) or not item["secret"].startswith("rcagent_"):raise ValueError("Invalid registration response")
    atomic_json(cache,{**item,"enrollment_hash":enrollment_hash})
    return item["secret"]
