#!/usr/bin/env bash
set -euo pipefail
umask 077

: "${BACKUP_DIRECTORY:?Set an encrypted-backup destination}"
: "${AGE_RECIPIENT:?Set a real age public recipient}"
: "${GPU_ENV_FILE:?Set the private GPU-node environment file}"

stack_root="${GPU_STACK_ROOT:-/srv/rheincompute}"
mkdir -p "$BACKUP_DIRECTORY"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
output="$BACKUP_DIRECTORY/rheincompute-litellm-$timestamp.dump.age"
temporary="$output.partial"
trap 'rm -f "$temporary"' EXIT

docker compose --env-file "$GPU_ENV_FILE" -f "$stack_root/compose.yml" \
  exec -T litellm-postgres pg_dump -U litellm -d litellm -Fc \
  | age -r "$AGE_RECIPIENT" -o "$temporary"
mv "$temporary" "$output"
trap - EXIT
printf 'Encrypted gateway backup created: %s\n' "$output"
