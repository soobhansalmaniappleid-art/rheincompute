# Encrypted database backups

These scripts stream PostgreSQL custom-format dumps into `age` encryption. Configure a real off-host backup destination, a public age recipient, and a scheduler on each host. Keep the private identity outside the application and test restoring backups before customer launch. The scripts do not delete older backups.

Control plane: `BACKUP_DIRECTORY=/private/backups AGE_RECIPIENT=age1... CONTROL_ENV_FILE=/private/control.env bash infrastructure/backups/backup-control-plane.sh`

GPU node: `BACKUP_DIRECTORY=/private/backups AGE_RECIPIENT=age1... GPU_ENV_FILE=/private/gpu.env bash infrastructure/backups/backup-gpu-node.sh`

## Recovery procedure

Restore first into an isolated recovery environment with the same PostgreSQL major version and no running application/worker. Use a **new empty database**, never the live database or `--clean` against production. Keep recovery ports private. Install `age` and make the protected recovery identity available outside the repository.

1. Retrieve the encrypted archive and its recorded checksum from the off-host destination. Verify the checksum before proceeding. Retain the original archive.
2. Create a new empty database in the isolated PostgreSQL container: `docker exec RECOVERY_CONTAINER createdb -U rheincompute -T template0 rheincompute_restore_check`. Substitute the actual recovery container and owner; the gateway uses owner `litellm` instead. Never use a live target.
3. From Bash with `set -euo pipefail`, decrypt directly into the target without a plaintext disk copy:

   ```bash
   age --decrypt --identity /private/recovery/identity.txt /private/backups/selected.dump.age \
     | docker exec -i RECOVERY_CONTAINER pg_restore -U rheincompute \
         -d rheincompute_restore_check --no-owner --no-acl --exit-on-error --single-transaction
   ```

4. Verify the Alembic revision, organization memberships, invoice/provider snapshots, audit records and row counts against the recorded source evidence. Run schema checks using a private `DATABASE_URL` for the recovery database. PostgreSQL ownership/grants must be reviewed for the target application user after `--no-owner --no-acl`.
5. Recover the **original** provider credential encryption key and the separately backed-up protected node configuration, WireGuard/SSH keys, gateway salts/keys and Caddy state where needed. A database dump alone does not recover these dependencies. Do not rotate an encryption key and expect old ciphertext to decrypt.
6. Verify application behavior in isolation, including tenant isolation and credential decryption. Invalidate restored web sessions before exposing the recovered application. Keep deployment jobs and gateway access disabled until remote node state has been reconciled; a restored queued job must not blindly re-run against live hardware.
7. Plan the cutover and rollback using the verified recovery database and matching application revision. Switch services only after these checks; record recovery duration and any data gap. Retain the previous database until the recovery has been accepted.

`python3 scripts/check-restore.py` performs an actual custom-format dump/restore between two disposable PostgreSQL servers and checks invoice snapshots, ownership and schema. It uses isolated fixtures and does **not** verify age encryption, the real off-host destination, protected key recovery or a production archive. Those checks are still required before accepting customer data.
