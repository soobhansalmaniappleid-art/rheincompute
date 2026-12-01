#!/usr/bin/env bash
# Run in Cloud Shell, not in the one-GiB application VM.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
# Operator settings live outside the repository: RC_PROJECT, RC_ZONE and RC_INSTANCE.
config=${RC_DEPLOY_CONFIG:-$HOME/.config/rheincompute/deploy.env}
# shellcheck disable=SC1090
[[ -f $config ]] && . "$config"
project=${RC_PROJECT:?Set RC_PROJECT (Google Cloud project ID) in $config}
zone=${RC_ZONE:?Set RC_ZONE (for example europe-west3-c) in $config}
instance=${RC_INSTANCE:?Set RC_INSTANCE (the VM name) in $config}
cd "$root"
command -v gcloud >/dev/null || { printf '%s\n' 'This command requires the authenticated Cloud Shell session.' >&2; exit 1; }
if [[ -f SOURCE_SHA256SUMS ]]; then
  sha256sum --quiet -c SOURCE_SHA256SUMS
fi

case ${1:-} in
  prepare)
    gcloud compute scp --project="$project" --zone="$zone" --tunnel-through-iap \
      scripts/google/prepare-host.sh "$instance:~/rheincompute-prepare-host.sh"
    gcloud compute ssh "$instance" --project="$project" --zone="$zone" --tunnel-through-iap \
      --command='sudo bash "$HOME/rheincompute-prepare-host.sh"'
    ;;
  build-transfer)
    [[ $(hostname -s) != "$instance" ]] || { printf '%s\n' 'Do not build on the target VM.' >&2; exit 1; }
    [[ -f RELEASE_ID ]] || { printf '%s\n' 'Use the unpacked, verified deployment bundle.' >&2; exit 1; }
    release=$(cat RELEASE_ID)
    [[ $release =~ ^rc-[a-f0-9]{16}$ ]] || exit 1
    # Docker's memory works for Cloud Shell and for a local Docker VM (Colima/Docker Desktop).
    [[ $(docker info --format '{{.MemTotal}}') -ge 1610612736 ]] || { printf '%s\n' 'Builder needs at least 1.5 GiB Docker memory; target VM was not changed.' >&2; exit 1; }
    [[ $(df -Pk . | awk 'NR==2 {print $4}') -ge 2097152 ]] || { printf '%s\n' 'Builder needs 2 GiB free space for the export.' >&2; exit 1; }
    docker info >/dev/null
    docker build --platform linux/amd64 -t "rheincompute-backend:$release" backend
    docker build --platform linux/amd64 -f infrastructure/docker/worker.Dockerfile -t "rheincompute-worker:$release" .
    docker build --platform linux/amd64 -t "rheincompute-frontend:$release" frontend
    docker pull --platform linux/amd64 postgres:17.6-alpine
    docker pull --platform linux/amd64 caddy:2.10.2-alpine
    mkdir -p runtime
    docker save --platform linux/amd64 "rheincompute-backend:$release" "rheincompute-worker:$release" \
      "rheincompute-frontend:$release" postgres:17.6-alpine caddy:2.10.2-alpine | gzip -1 > runtime/images.tar.gz
    # Stores assign their own image IDs on load; the layer digests are what must survive the transfer.
    : > runtime/IMAGE_IDS
    for tag in "rheincompute-backend:$release" "rheincompute-worker:$release" "rheincompute-frontend:$release" \
      postgres:17.6-alpine caddy:2.10.2-alpine; do
      printf '%s linux/amd64 ["%s"]\n' \
        "$(docker image inspect --platform linux/amd64 --format '{{json .RootFS.Layers}}' "$tag" | shasum -a 256 | cut -d' ' -f1)" "$tag" >> runtime/IMAGE_IDS
    done
    cp RELEASE_ID runtime/RELEASE_ID
    cp -R infrastructure/docker infrastructure/caddy infrastructure/backups runtime/
    (cd runtime; sha256sum images.tar.gz IMAGE_IDS RELEASE_ID docker/control-plane-small.compose.yml caddy/Caddyfile \
      backups/backup-control-plane.sh > SHA256SUMS)
    tar -czf "rheincompute-runtime-$release.tar.gz" -C runtime .
    sha256sum "rheincompute-runtime-$release.tar.gz"
    gcloud compute scp --project="$project" --zone="$zone" --tunnel-through-iap \
      "rheincompute-runtime-$release.tar.gz" "$instance:~/rheincompute-runtime-$release.tar.gz"
    printf '%s\n' 'Images transferred. They are not loaded or started yet; preserve the displayed archive checksum.'
    ;;
  install)
    release=$(cat RELEASE_ID)
    [[ $release =~ ^rc-[a-f0-9]{16}$ ]] || exit 1
    gcloud compute scp --project="$project" --zone="$zone" --tunnel-through-iap \
      scripts/google/install-runtime.sh "$instance:~/rheincompute-install-runtime.sh"
    gcloud compute ssh "$instance" --project="$project" --zone="$zone" --tunnel-through-iap \
      --command="sudo bash \"\$HOME/rheincompute-install-runtime.sh\" install \"\$HOME/rheincompute-runtime-$release.tar.gz\""
    ;;
  create-admin)
    gcloud compute ssh "$instance" --project="$project" --zone="$zone" --tunnel-through-iap \
      --command='sudo bash "$HOME/rheincompute-install-runtime.sh" create-admin' -- -t
    ;;
  configure-backups)
    # Only the public age recipient leaves this machine; the identity stays with the operator.
    recipient=${2:-$(cat "$HOME/.config/rheincompute/backup-recipient.txt" 2>/dev/null || true)}
    [[ $recipient =~ ^age1[0-9a-z]{58}$ ]] || { printf '%s\n' 'Pass an age public recipient (age1...).' >&2; exit 1; }
    gcloud compute scp --project="$project" --zone="$zone" --tunnel-through-iap \
      scripts/google/install-runtime.sh "$instance:~/rheincompute-install-runtime.sh"
    gcloud compute ssh "$instance" --project="$project" --zone="$zone" --tunnel-through-iap \
      --command="sudo bash \"\$HOME/rheincompute-install-runtime.sh\" configure-backups $recipient"
    ;;
  set-secret)
    # Prompts without echo here and streams the value over IAP SSH; it is never printed or logged.
    name=${2:-}
    [[ $name =~ ^(STRIPE_SECRET_KEY|STRIPE_WEBHOOK_SECRET|SMTP_HOST|SMTP_PORT|SMTP_USERNAME|SMTP_PASSWORD|MAIL_FROM|SMALL_BUSINESS|INVOICE_VAT_RATE)$ ]] || {
      printf '%s\n' 'Usage: set-secret STRIPE_SECRET_KEY|STRIPE_WEBHOOK_SECRET|SMTP_HOST|SMTP_PORT|SMTP_USERNAME|SMTP_PASSWORD|MAIL_FROM|SMALL_BUSINESS|INVOICE_VAT_RATE' >&2; exit 2; }
    read -rsp "$name: " value; printf '\n'
    # Google shows App passwords in groups of four; the spaces are not part of the password.
    [[ $name == SMTP_PASSWORD ]] && value=${value//[[:space:]]/}
    printf 'Received %d characters.\n' "${#value}"
    gcloud compute scp --project="$project" --zone="$zone" --tunnel-through-iap \
      scripts/google/install-runtime.sh "$instance:~/rheincompute-install-runtime.sh"
    printf '%s\n' "$value" | gcloud compute ssh "$instance" --project="$project" --zone="$zone" --tunnel-through-iap \
      --command="sudo bash \"\$HOME/rheincompute-install-runtime.sh\" set-secret $name"
    unset value
    ;;
  open-web)
    # Allows only HTTP/HTTPS (and HTTP/3) to this VM, above the existing deny-all rule.
    if ! gcloud compute firewall-rules describe rc-free-allow-web --project="$project" >/dev/null 2>&1; then
      gcloud compute firewall-rules create rc-free-allow-web --project="$project" --direction=INGRESS \
        --priority=900 --action=ALLOW --rules=tcp:80,tcp:443,udp:443 \
        --source-ranges=0.0.0.0/0 --target-tags=rc-free-web
    fi
    gcloud compute instances add-tags "$instance" --project="$project" --zone="$zone" --tags=rc-free-web
    ;;
  reserve-ip)
    # Keeps the current address after a VM stop; reserved addresses may be billed.
    address=$(gcloud compute instances describe "$instance" --project="$project" --zone="$zone" \
      --format='value(networkInterfaces[0].accessConfigs[0].natIP)')
    gcloud compute addresses create rheincompute-web --project="$project" --region="${zone%-*}" \
      --addresses="$address" --network-tier=STANDARD
    ;;
  *) printf '%s\n' 'Usage: bash scripts/google/cloud-shell.sh prepare|build-transfer|install|create-admin|configure-backups|set-secret|open-web|reserve-ip' >&2; exit 2 ;;
esac
