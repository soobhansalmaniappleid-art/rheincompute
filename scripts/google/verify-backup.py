"""Restore the newest encrypted Google VM backup into a disposable local PostgreSQL.

Run from the repository root on the operator machine that holds the age identity:
    python3 scripts/google/verify-backup.py
The archive stays encrypted in transit and on disk; it is decrypted only into the
disposable database's pg_restore stream and the temporary copy is deleted afterwards.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from local_postgres import postgres  # noqa: E402

def deploy_config():
    """RC_PROJECT/RC_ZONE/RC_INSTANCE from the environment or the operator's deploy.env outside the repo."""
    values = {}
    path = Path(os.environ.get("RC_DEPLOY_CONFIG", Path.home() / ".config/rheincompute/deploy.env"))
    if path.is_file():
        for line in path.read_text().splitlines():
            key, _, value = line.partition("=")
            if key.strip().startswith("RC_"):
                values[key.strip()] = value.strip().strip('"')
    values.update({key: os.environ[key] for key in ("RC_PROJECT", "RC_ZONE", "RC_INSTANCE") if key in os.environ})
    missing = [key for key in ("RC_PROJECT", "RC_ZONE", "RC_INSTANCE") if not values.get(key)]
    if missing:
        sys.exit(f"Set {', '.join(missing)} in {path} or the environment.")
    return values["RC_PROJECT"], values["RC_ZONE"], values["RC_INSTANCE"]


PROJECT, ZONE, INSTANCE = deploy_config()
BACKUPS = "/var/backups/rheincompute"
IDENTITY = Path(os.environ.get("RHEINCOMPUTE_BACKUP_IDENTITY",
                               Path.home() / ".config/rheincompute/backup-identity.txt"))


def remote(command):
    result = subprocess.run(["gcloud", "compute", "ssh", INSTANCE, f"--project={PROJECT}", f"--zone={ZONE}",
                             "--tunnel-through-iap", "--quiet", f"--command={command}"],
                            check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return result.stdout


def main():
    if not IDENTITY.is_file():
        sys.exit(f"Backup identity not found at {IDENTITY}")
    latest = remote(f"sudo find {BACKUPS} -maxdepth 1 -name 'rheincompute-control-*.dump.age' "
                    "-printf '%T@ %f\\n' | sort -n | tail -1 | cut -d' ' -f2").decode().strip()
    if not latest:
        sys.exit("No encrypted backup found on the VM")
    expected = remote(f"sudo cat {BACKUPS}/{latest}.sha256").decode().split()[0]
    with tempfile.TemporaryDirectory() as directory:
        archive = Path(directory) / latest
        archive.write_bytes(remote(f"sudo cat {BACKUPS}/{latest}"))
        size = archive.stat().st_size
        actual = hashlib.sha256(archive.read_bytes()).hexdigest()
        if actual != expected:
            sys.exit(f"Checksum mismatch for {latest}")
        with postgres() as env:
            container = env["RHEINCOMPUTE_CHECK_CONTAINER"]
            decrypt = subprocess.Popen(["age", "--decrypt", "--identity", str(IDENTITY), str(archive)],
                                       stdout=subprocess.PIPE)
            restore = subprocess.run(["docker", "exec", "-i", container, "pg_restore", "-U", "postgres",
                                      "-d", "rheincompute_test", "--no-owner", "--no-acl", "--exit-on-error",
                                      "--single-transaction"], stdin=decrypt.stdout)
            decrypt.stdout.close()
            if decrypt.wait() or restore.returncode:
                sys.exit("Decryption or restore failed")
            query = ("select (select version_num from alembic_version), (select count(*) from users), "
                     "(select count(*) from organizations), (select count(*) from leads)")
            row = subprocess.run(["docker", "exec", container, "psql", "-U", "postgres", "-d", "rheincompute_test",
                                  "-tAc", query], check=True, capture_output=True, text=True).stdout.strip()
    revision, users, organizations, leads = row.split("|")
    print(f"Restored {latest} ({size} bytes, temporary copy deleted): "
          f"checksum ok, alembic {revision}, users {users}, organizations {organizations}, leads {leads}")


if __name__ == "__main__":
    main()
