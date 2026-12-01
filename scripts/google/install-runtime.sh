#!/usr/bin/env bash
# Run through IAP with sudo on the control-plane VM after cloud-shell.sh build-transfer.
#   install <runtime archive>   verify, load images, create private config, start the stack
#   create-admin                prompt for the first super administrator (needs a TTY)
set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }
[[ ${EUID} -eq 0 ]] || die "Run this script with sudo on the target VM."
[[ $(hostname -s) =~ ^rheincompute-(free|fra)$ ]] || die "Refusing to run on a host other than the RheinCompute VMs."
command -v docker >/dev/null || die "Docker is missing; run cloud-shell.sh prepare first."

config_dir=/etc/rheincompute
env_file=$config_dir/control-plane.env
releases=/opt/rheincompute/releases
current=/opt/rheincompute/current

compose() {
  docker compose --env-file "$env_file" -f "$current/docker/control-plane-small.compose.yml" "$@"
}

random_secret() { python3 -c 'import secrets; print(secrets.token_urlsafe(32))'; }
# Fernet keys are 32 random bytes in URL-safe base64.
fernet_key() { python3 -c 'import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())'; }

write_env() {
  local release=$1 password
  password=$(random_secret)
  (
    umask 077
    cat > "$env_file" <<EOF
# Generated on the VM by install-runtime.sh. Never copy this file into Git or chat.
RC_FRONTEND_IMAGE=rheincompute-frontend:$release
RC_BACKEND_IMAGE=rheincompute-backend:$release
RC_WORKER_IMAGE=rheincompute-worker:$release
PUBLIC_DOMAIN=rheincompute.de
POSTGRES_PASSWORD=$password
DATABASE_URL=postgresql+psycopg://rheincompute:$password@postgres:5432/rheincompute
PROVIDER_CREDENTIAL_KEY=$(fernet_key)
GPU_NODE_SECRET_HOST_DIR=$config_dir/gpu-nodes
SSH_KEY_HOST_PATH=$config_dir/ssh/id_ed25519
KNOWN_HOSTS_HOST_PATH=$config_dir/ssh/known_hosts
EOF
  )
}

point_env_at_release() {
  local release=$1 name
  for name in frontend backend worker; do
    local key="RC_${name^^}_IMAGE"
    grep -q "^$key=" "$env_file" || die "$env_file has no $key line; review it manually."
    sed -i "s|^$key=.*|$key=rheincompute-$name:$release|" "$env_file"
  done
}

install_release() {
  local archive=${1:-}
  [[ -f $archive && ! -L $archive ]] || die "Pass the transferred runtime archive path."
  [[ $(basename "$archive") =~ ^rheincompute-runtime-(rc-[a-f0-9]{16})\.tar\.gz$ ]] || die "Unexpected archive name."
  local release=${BASH_REMATCH[1]} target=$releases/${BASH_REMATCH[1]}

  install -d -m 0755 "$releases"
  if [[ ! -d $target ]]; then
    local staging
    staging=$(mktemp -d "$releases/.staging.XXXXXX")
    tar -xzf "$archive" -C "$staging" --no-same-owner
    mv "$staging" "$target"
  fi
  cd "$target"
  [[ $(tr -d '\n' < RELEASE_ID) == "$release" ]] || die "Archive name and RELEASE_ID differ."
  sha256sum --quiet -c SHA256SUMS

  gunzip -c images.tar.gz | docker load --quiet
  while read -r id _ tags; do
    local tag
    tag=$(sed -E 's/^\["([^"]+)".*/\1/' <<<"$tags")
    [[ $(docker image inspect --format '{{json .RootFS.Layers}}' "$tag" | sha256sum | cut -d' ' -f1) == "$id" ]] || die "Loaded image $tag does not match IMAGE_IDS."
  done < IMAGE_IDS

  install -d -m 0700 "$config_dir" "$config_dir/gpu-nodes" "$config_dir/ssh"
  if [[ -f $env_file ]]; then
    point_env_at_release "$release"
  else
    write_env "$release"
  fi
  chmod 0600 "$env_file"
  # The worker's identity for GPU nodes; its public half is added to each node during onboarding.
  [[ -f $config_dir/ssh/id_ed25519 ]] || ssh-keygen -q -t ed25519 -N "" -C "rheincompute-worker" -f "$config_dir/ssh/id_ed25519"
  [[ -f $config_dir/ssh/known_hosts ]] || install -m 0600 /dev/null "$config_dir/ssh/known_hosts"

  ln -sfn "$target" "$current"
  compose config --quiet
  compose up -d --no-build --remove-orphans
  # The Caddyfile mount path stays the same through the `current` symlink, so Compose
  # cannot see a changed file; recreate Caddy so each release's config applies.
  compose up -d --no-build --no-deps --force-recreate caddy
  compose ps
  prune_releases "$release"
  printf 'Release %s is starting. Worker public key for GPU nodes:\n' "$release"
  cat "$config_dir/ssh/id_ed25519.pub"
}

# Keeps the running release and the two before it (for rollback); older releases, their
# transferred archives and their images are removed so a small disk does not fill up.
prune_releases() {
  local running=$1 old name home
  home=$(getent passwd "${SUDO_USER:-root}" | cut -d: -f6)
  mapfile -t old < <(find "$releases" -mindepth 1 -maxdepth 1 -type d -name 'rc-*' -printf '%T@ %f\n' \
    | sort -rn | awk 'NR>3 {print $2}')
  for name in "${old[@]}"; do
    [[ $name =~ ^rc-[a-f0-9]{16}$ && $name != "$running" ]] || continue
    rm -rf -- "${releases:?}/$name"
    [[ -n $home ]] && rm -f -- "$home/rheincompute-runtime-$name.tar.gz"
    docker image rm "rheincompute-frontend:$name" "rheincompute-backend:$name" "rheincompute-worker:$name" >/dev/null 2>&1 || true
  done
  find "$releases" -mindepth 1 -maxdepth 1 -type d -name '.staging.*' -mmin +60 -exec rm -rf -- {} +
}

create_admin() {
  [[ -t 0 ]] || die "create-admin needs an interactive terminal."
  local email password confirm
  read -rp "Administrator email: " email
  [[ $email == *@*.* ]] || die "Enter a valid email address."
  while true; do
    read -rsp "Password (16+ characters): " password; printf '\n'
    if (( ${#password} < 16 )); then
      printf 'Too short (%d characters); use at least 16.\n' "${#password}"
      continue
    fi
    read -rsp "Repeat password: " confirm; printf '\n'
    [[ $password == "$confirm" ]] && break
    printf '%s\n' "Passwords differ; try again."
  done
  ADMIN_EMAIL=$email ADMIN_PASSWORD=$password compose exec -T -e ADMIN_EMAIL -e ADMIN_PASSWORD backend \
    python -m app.core.create_admin
}

configure_backups() {
  local recipient=${1:-} backup_env=$config_dir/backup.env backup_dir=/var/backups/rheincompute
  [[ $recipient =~ ^age1[0-9a-z]{58}$ ]] || die "Pass an age public recipient (age1...)."
  [[ -f $current/backups/backup-control-plane.sh ]] || die "The current release has no backup script; install a newer release first."
  command -v age >/dev/null || { apt-get update -qq && apt-get install -y --no-install-recommends age; }
  install -d -m 0700 "$backup_dir"
  # Paths go through the `current` symlink so later releases use their own script and Compose file.
  (
    umask 077
    cat > "$backup_env" <<EOF
AGE_RECIPIENT=$recipient
BACKUP_DIRECTORY=$backup_dir
BACKUP_RETENTION_DAYS=14
CONTROL_ENV_FILE=$env_file
CONTROL_COMPOSE_FILE=$current/docker/control-plane-small.compose.yml
EOF
  )
  cat > /etc/systemd/system/rheincompute-backup.service <<EOF
[Unit]
Description=Encrypted RheinCompute database backup
Wants=docker.service
After=docker.service

[Service]
Type=oneshot
EnvironmentFile=$backup_env
ExecStart=/usr/bin/bash $current/backups/backup-control-plane.sh
EOF
  cat > /etc/systemd/system/rheincompute-backup.timer <<'EOF'
[Unit]
Description=Daily encrypted RheinCompute database backup

[Timer]
OnCalendar=*-*-* 03:15:00 UTC
RandomizedDelaySec=15m
Persistent=true

[Install]
WantedBy=timers.target
EOF
  systemctl daemon-reload
  systemctl enable --now rheincompute-backup.timer
  if ! systemctl start rheincompute-backup.service; then
    journalctl -u rheincompute-backup.service -n 20 --no-pager
    die "The first backup failed."
  fi
  ls -l "$backup_dir"
  systemctl list-timers rheincompute-backup.timer --no-pager
}

set_secret() {
  # The value arrives on stdin so it never appears in process lists or shell history.
  local name=${1:-} value pattern
  case $name in
    STRIPE_SECRET_KEY) pattern='^(sk|rk)_(test|live)_[A-Za-z0-9]{16,}$' ;;
    STRIPE_WEBHOOK_SECRET) pattern='^whsec_[A-Za-z0-9]{16,}$' ;;
    SMTP_HOST) pattern='^[A-Za-z0-9.-]{3,253}$' ;;
    SMTP_PORT) pattern='^(465|587)$' ;;
    SMTP_USERNAME) pattern='^[^[:space:]]{1,200}$' ;;
    SMTP_PASSWORD) pattern='^[^[:space:]"]{8,200}$' ;;
    SMALL_BUSINESS) pattern='^(true|false)$' ;;
    INVOICE_VAT_RATE) pattern='^(0|7|19)$' ;;
    MAIL_FROM) pattern='^[^[:space:]@]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$' ;;
    *) die "Unsupported secret name." ;;
  esac
  IFS= read -r value || true
  [[ $value =~ $pattern && $value != *"'"* ]] || die "The value does not look like a valid $name."
  [[ -f $env_file ]] || die "Install a release first."
  local updated
  updated=$(mktemp "$config_dir/.env.XXXXXX")
  grep -v "^$name=" "$env_file" > "$updated" || true
  printf '%s=%s\n' "$name" "$value" >> "$updated"
  chmod 0600 "$updated"
  mv "$updated" "$env_file"
  compose up -d --no-build --no-deps backend worker
  printf '%s stored; backend and worker restarted.\n' "$name"
}

# Installs, secret changes and backup setup restart containers; run them one at a time.
exec 9>/run/lock/rheincompute-runtime.lock
flock -w 600 9 || die "Another RheinCompute operation is still running on this host; try again later."

case ${1:-} in
  install) install_release "${2:-}" ;;
  create-admin) create_admin ;;
  configure-backups) configure_backups "${2:-}" ;;
  set-secret) set_secret "${2:-}" ;;
  *) die "Usage: sudo bash install-runtime.sh install <archive> | create-admin | configure-backups <age recipient> | set-secret <name>" ;;
esac
