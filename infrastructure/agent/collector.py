#!/usr/bin/env python3
"""Read-only Linux GPU/host collector. No remote command execution or dependencies."""
import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit


def number(value):
    try:
        result=float(value)
        return result if math.isfinite(result) and result>=0 else None
    except (ValueError,TypeError):
        return None


def gpu_samples():
    try:
        result=subprocess.run(["/usr/bin/nvidia-smi","--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
            "--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=5,check=True)
        fields=("utilization_pct","memory_used_mib","memory_total_mib","temperature_c","power_w")
        return [{"index":int(row[0]),"name":row[1].strip(),**dict(zip(fields,map(number,row[2:])))}
            for row in csv.reader(result.stdout.splitlines(),skipinitialspace=True) if len(row)==7][:64]
    except (OSError,subprocess.SubprocessError,ValueError):
        return []


def host_sample(disk_path, previous=None):
    cpu=[int(value) for value in Path("/proc/stat").read_text().splitlines()[0].split()[1:9]]
    idle,total=cpu[3]+cpu[4],sum(cpu)
    memory={row.split(":")[0]:int(row.split()[1]) for row in Path("/proc/meminfo").read_text().splitlines() if ":" in row}
    disk=os.statvfs(disk_path)
    rx=tx=0
    for row in Path("/proc/net/dev").read_text().splitlines()[2:]:
        name,values=row.split(":",1)
        if name.strip()!="lo":
            parts=values.split();rx+=int(parts[0]);tx+=int(parts[8])
    clock=time.monotonic()
    elapsed=clock-previous[0] if previous else 0
    metrics={"observed_at":datetime.now(timezone.utc).isoformat(),
        "cpu_pct":None if not previous or total<=previous[2] else round(100*(1-(idle-previous[1])/(total-previous[2])),2),
        "ram_pct":round(100*(1-memory["MemAvailable"]/memory["MemTotal"]),2),
        "disk_pct":round(100*(1-disk.f_bavail/disk.f_blocks),2) if disk.f_blocks else None,
        "network_rx_bytes_per_sec":(rx-previous[3])/elapsed if previous and elapsed>0 and rx>=previous[3] else None,
        "network_tx_bytes_per_sec":(tx-previous[4])/elapsed if previous and elapsed>0 and tx>=previous[4] else None,
        "gpus":gpu_samples()}
    return metrics,(clock,idle,total,rx,tx)


def config(path):
    source=Path(path)
    if stat.S_IMODE(source.stat().st_mode)&0o077:
        raise ValueError("Agent configuration must have mode 0600")
    values=json.loads(source.read_text())
    url=urlsplit(values["control_plane_url"])
    if url.scheme!="https" or not url.netloc or url.username or url.password or url.query or url.fragment or url.path not in ("","/"):
        raise ValueError("A plain HTTPS Control Plane origin is required")
    if not values["token"].startswith(("rcagent_","rcenroll_")) or not 40<=len(values["token"])<=256:
        raise ValueError("Invalid agent credential")
    return values


def deliver(values,journal,secret,inventory,request,version):
    pending=journal.pending()
    response=request(values["control_plane_url"],"/api/v1/agent/telemetry",secret,
        {"samples":pending,"agent_version":version,"inventory":inventory,"dropped_samples":journal.dropped()})
    accepted=response.get("accepted_sample_ids") if isinstance(response,dict) else None
    if not isinstance(accepted,list) or not all(isinstance(value,str) for value in accepted) or not set(accepted).issubset({item["sample_id"] for item in pending}):
        raise ValueError("Invalid telemetry acknowledgement")
    journal.acknowledge(accepted)


def main():
    from uuid import uuid4
    from journal import Journal
    from discovery import inventory
    from transport import VERSION,credential,request
    os.umask(0o077)
    values=config(sys.argv[1] if len(sys.argv)>1 else "/etc/rheincompute/agent.json")
    state_directory=values.get("state_directory","/var/lib/rheincompute-agent")
    journal=Journal(Path(state_directory)/"telemetry.sqlite3")
    previous=None
    while True:
        try:
            metrics,previous=host_sample(values.get("disk_path","/srv/data"),previous)
            journal.add({**metrics,"sample_id":str(uuid4())})
        except (OSError,ValueError,KeyError):
            print("Hardware sample unavailable; existing journal retained",flush=True)
        try:
            secret=credential(values,state_directory)
            deliver(values,journal,secret,inventory(values.get("disk_path","/srv/data")),request,VERSION)
        except HTTPError as error:
            print("Telemetry rejected (HTTP %s); unacknowledged journal retained"%error.code,flush=True)
        except (OSError,URLError,ValueError,KeyError):
            print("Telemetry unavailable; check connection/enrollment/expiry. Unacknowledged journal retained",flush=True)
        time.sleep(45)


if __name__=="__main__": main()
