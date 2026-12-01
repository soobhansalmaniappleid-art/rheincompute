"""Export an allowlisted source bundle for a build in authenticated Cloud Shell."""
import argparse
import hashlib
import io
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]


def source_paths():
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "frontend", "backend", "infrastructure", ".dockerignore"],
        cwd=ROOT,
    ).decode().split("\0")
    extra = [
        "scripts/google/prepare-host.sh", "scripts/google/cloud-shell.sh", "scripts/google/install-runtime.sh",
        "infrastructure/docker/control-plane-small.compose.yml",
        "infrastructure/docker/control-plane-small.env.example",
    ]
    forbidden = {".env", ".git", ".venv", ".next", "node_modules", "__pycache__", ".pytest_cache"}
    for name in sorted(set(filter(None, tracked + extra))):
        path = Path(name)
        if "\n" in name or "\\" in name:
            raise RuntimeError(f"Unsupported manifest path: {name!r}")
        if any(part in forbidden for part in path.parts):
            raise RuntimeError(f"Private/generated path in allowlist: {name}")
        if path.name.endswith((".env", ".host.json", ".agent.json", ".wg.conf", ".pyc")) or path.name in {"known_hosts", "wg0.conf"} or path.name.startswith("id_ed25519"):
            raise RuntimeError(f"Private path in allowlist: {name}")
        actual = ROOT / path
        if actual.is_symlink() or not actual.is_file():
            raise RuntimeError(f"Only ordinary source files are allowed: {name}")
        yield name, actual.read_bytes()


def package(destination):
    files = list(source_paths())
    checksums = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files)
    release = "rc-" + hashlib.sha256(checksums.encode()).hexdigest()[:16]
    with tarfile.open(destination, "x:gz") as archive:
        for name, data in files + [("SOURCE_SHA256SUMS", checksums.encode()), ("RELEASE_ID", (release + "\n").encode())]:
            entry = tarfile.TarInfo("rheincompute-deploy/" + name)
            entry.size = len(data)
            entry.mode = 0o644
            entry.mtime = 0
            archive.addfile(entry, io.BytesIO(data))
    with Path(destination).open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    print(f"Release: {release}\nArchive: {destination}\nSHA256: {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    package(parser.parse_args().destination)
