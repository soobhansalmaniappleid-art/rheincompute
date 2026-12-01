"""Read-only discovery from bounded commands and Linux public system files."""
import json,os,platform,re,shutil,subprocess
from pathlib import Path


def command(argv):
    try:return subprocess.run(argv,capture_output=True,text=True,timeout=5,check=True).stdout.strip()[:1000]
    except (OSError,subprocess.SubprocessError):return None


def inventory(disk_path):
    result={"architecture":platform.machine(),"cpu_cores":os.cpu_count(),"cuda_compatibility":None,
        "toolkit_status":"installed_unverified" if shutil.which("nvidia-ctk") else "unavailable",
        "vllm_service":"unknown","litellm_service":"unknown"}
    try:
        values={line.split("=",1)[0]:line.split("=",1)[1].strip('"') for line in Path("/etc/os-release").read_text().splitlines() if "=" in line}
        result["operating_system"]=values.get("PRETTY_NAME")
        result["cpu_model"]=next((line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),None)
        result["ram_bytes"]=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal:")))*1024
        disk=os.statvfs(disk_path);result["storage_bytes"]=disk.f_blocks*disk.f_frsize
    except (OSError,ValueError,StopIteration):pass
    driver=command(["/usr/bin/nvidia-smi","--query-gpu=driver_version","--format=csv,noheader"])
    result["nvidia_driver_version"]=driver.splitlines()[0] if driver and re.fullmatch(r"[0-9]{2,4}(\.[0-9]+){1,3}",driver.splitlines()[0]) else None
    docker=command(["/usr/bin/docker","--version"])
    result["docker_version"]=docker[:120] if docker else None
    active=command(["/usr/bin/systemctl","is-active","docker"])
    result["docker_service"]="active" if active=="active" else "unknown"
    return result
