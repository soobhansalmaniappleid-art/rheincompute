"""Validate playbooks and safe callback output inside a local worker image."""
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
image=sys.argv[1] if len(sys.argv)>1 else "rheincompute-worker:local"
mount=f"type=bind,source={root / 'infrastructure'},target=/infra,readonly"
command=["docker","run","--rm","--env","ANSIBLE_CONFIG=/infra/ansible/ansible.cfg","--mount",mount,"--entrypoint"]
subprocess.run(command+["sh",image,"-c",
    "ansible-playbook -i /infra/ansible/inventory/hosts.example.ini --syntax-check /infra/ansible/playbooks/*.yml"],check=True)
check = r'''
import json, os, subprocess, tempfile
from pathlib import Path
from jinja2 import Environment, StrictUndefined
source=Path("/infra/ansible/roles/docker-access/templates/docker-access.sh.j2").read_text()
rendered=Environment(undefined=StrictUndefined).from_string(source).render(wireguard_ip="10.0.0.8",management_wireguard_ip="10.0.0.1")
subprocess.run(["sh","-n"],input=rendered,text=True,check=True)
with tempfile.TemporaryDirectory() as directory:
    path=Path(directory)
    events=path/"events.jsonl";events.touch(mode=0o600)
    playbook=path/"callback.yml"
    playbook.write_text("""
- hosts: all
  gather_facts: false
  tasks:
    - name: Safe private operation
      ansible.builtin.debug:
        msg: sk-controlled-secret-must-not-be-recorded
      no_log: true
    - name: Safe failed operation
      ansible.builtin.fail:
        msg: sk-controlled-secret-must-not-be-recorded
      ignore_errors: true
    - name: Safe skipped operation
      ansible.builtin.debug:
        msg: unused
      when: false
""")
    result=subprocess.run(["ansible-playbook","-i","localhost,","-c","local",str(playbook)],
        env={**os.environ,"RHEINCOMPUTE_JOB_EVENTS_FILE":str(events)},capture_output=True,text=True)
    assert result.returncode==0, "Controlled callback verification playbook failed"
    content=events.read_text()
    records=[json.loads(line) for line in content.splitlines()]
    assert {row["status"] for row in records}=={"ok","failed","skipped"}
    assert all(set(row)=={"task","status","created_at"} for row in records)
    assert "sk-controlled-secret-must-not-be-recorded" not in content
print("Ansible callback and rendered firewall shell syntax passed; no GPU or live firewall exercised.")
'''
subprocess.run(command+["python",image,"-c",check],check=True)
