#!/usr/bin/env bash
set -euo pipefail
umask 077

: "${BACKUP_DIRECTORY:?Set an encrypted-backup destination}"
: "${AGE_RECIPIENT:?Set a real age public recipient}"
: "${CONTROL_ENV_FILE:?Set the private control-plane environment file}"

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
compose_file="${CONTROL_COMPOSE_FILE:-$project_root/infrastructure/docker/control-plane.compose.yml}"
# Encrypted archives older than this are pruned after a successful backup; 0 keeps everything.
retention_days="${BACKUP_RETENTION_DAYS:-0}"
[[ $retention_days =~ ^[0-9]+$ ]] || { printf '%s\n' "BACKUP_RETENTION_DAYS must be a whole number." >&2; exit 1; }

mkdir -p "$BACKUP_DIRECTORY"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
output="$BACKUP_DIRECTORY/rheincompute-control-$timestamp.dump.age"
temporary="$output.partial"
trap 'rm -f "$temporary"' EXIT

docker compose --env-file "$CONTROL_ENV_FILE" -f "$compose_file" \
  exec -T postgres pg_dump -U rheincompute -d rheincompute -Fc \
  | age -r "$AGE_RECIPIENT" -o "$temporary"
mv "$temporary" "$output"
trap - EXIT
(cd "$BACKUP_DIRECTORY" && sha256sum "$(basename "$output")" > "$(basename "$output").sha256")
printf 'Encrypted control-plane backup created: %s\n' "$output"

if (( retention_days > 0 )); then
  find "$BACKUP_DIRECTORY" -maxdepth 1 -type f -name 'rheincompute-control-*.dump.age*' \
    -mtime "+$retention_days" -print -delete
fi
