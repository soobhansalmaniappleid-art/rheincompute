#!/usr/bin/env bash
# Run through IAP with sudo on the existing, dedicated Google test VM.
set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }
[[ ${EUID} -eq 0 ]] || die "Run this script with sudo on the target VM."
[[ $(hostname -s) =~ ^rheincompute-(free|fra)$ ]] || die "Refusing to prepare a host other than the RheinCompute VMs."
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || die "Ubuntu 24.04 is required."
[[ $(dpkg --print-architecture) == amd64 ]] || die "This release targets amd64."
[[ $(df -Pk /var/lib | awk 'NR==2 {print $4}') -ge 6291456 ]] || die "At least 6 GiB free disk is required."

swapfile=/var/lib/rheincompute/swapfile
active_swap=$(swapon --show --bytes --noheadings --output SIZE | awk '{total+=$1} END {printf "%.0f",total}')
if [[ $active_swap -lt 2147483648 ]]; then
  install -d -m 0700 /var/lib/rheincompute
  [[ ! -L $swapfile ]] || die "Refusing a symlink at the swap path."
  if [[ -e $swapfile ]]; then
    [[ -f $swapfile && $(stat -c '%u:%a:%s' "$swapfile") == 0:600:2147483648 ]] || die "Existing swap path needs manual review."
    [[ $(blkid -p -s TYPE -o value "$swapfile") == swap ]] || die "Existing file is not swap; refusing to overwrite it."
  else
    (umask 077; fallocate -l 2G "$swapfile")
    chmod 0600 "$swapfile"
    mkswap "$swapfile"
  fi
  if ! swapon --show --noheadings --output NAME | awk -v path="$swapfile" '$1==path {found=1} END {exit !found}'; then
    swapon "$swapfile"
  fi
fi
# Complete persistence even if a previous run stopped after swapon succeeded.
if swapon --show --noheadings --output NAME | awk -v path="$swapfile" '$1==path {found=1} END {exit !found}'; then
  [[ ! -L $swapfile && -f $swapfile && $(stat -c '%u:%a:%s' "$swapfile") == 0:600:2147483648 ]] || die "Active project swap path needs review."
  if ! awk -v path="$swapfile" '$1==path && $3=="swap" {found=1} END {exit !found}' /etc/fstab; then
    if awk -v path="$swapfile" '$1==path {found=1} END {exit !found}' /etc/fstab; then
      die "Existing fstab entry for this path needs review."
    fi
    printf '%s none swap sw 0 0\n' "$swapfile" >> /etc/fstab
  fi
fi

engine_version='5:29.2.1-1~ubuntu.24.04~noble'
containerd_version='2.2.1-1~ubuntu.24.04~noble'
compose_version='5.1.0-1~ubuntu.24.04~noble'
buildx_version='0.30.1-1~ubuntu.24.04~noble'

if command -v docker >/dev/null; then
  docker info >/dev/null || die "An existing Docker installation needs review."
  docker compose version >/dev/null || die "Existing Docker has no Compose plugin; review it before changing packages."
else
  for package in docker.io docker-compose docker-compose-v2 podman-docker containerd runc; do
    status=$(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null || true)
    [[ $status != installed ]] || die "Conflicting package $package is installed; refusing automatic removal."
  done
  apt-get update
  apt-get install -y --no-install-recommends ca-certificates curl
  install -d -m 0755 /etc/apt/keyrings
  tempdir=$(mktemp -d)
  trap 'rm -rf "$tempdir"' EXIT
  curl --fail --silent --show-error --proto '=https' --tlsv1.2 \
    https://download.docker.com/linux/ubuntu/gpg -o "$tempdir/docker.asc"
  cat > "$tempdir/docker.sources" <<'EOF'
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: noble
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/docker.asc
EOF
  for destination in /etc/apt/keyrings/docker.asc /etc/apt/sources.list.d/docker.sources; do
    source_file="$tempdir/$(basename "$destination")"
    [[ ! -e $destination ]] || cmp -s "$source_file" "$destination" || die "Existing $destination differs; review it before proceeding."
    install -m 0644 "$source_file" "$destination"
  done
  apt-get update
  apt-get install -y --no-install-recommends \
    "docker-ce=$engine_version" "docker-ce-cli=$engine_version" \
    "containerd.io=$containerd_version" "docker-compose-plugin=$compose_version" \
    "docker-buildx-plugin=$buildx_version"
  systemctl enable --now docker
fi

docker version --format '{{.Server.Version}}'
docker compose version
free -h
df -h /
printf '%s\n' 'Host preparation finished. No application has been deployed by this script.'
