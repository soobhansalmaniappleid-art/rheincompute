# Backup and restore

Follow the [encrypted backup and isolated recovery procedure](../../infrastructure/backups/README.md). Protect encryption keys and node/SSH/VPN secrets separately; a database dump cannot recreate them.

`python3 scripts/check-restore.py` checks an actual custom-format dump/restore between disposable PostgreSQL servers, including schema, ownership and invoice snapshots. It does not prove a real encrypted off-host archive or secret recovery. Perform that drill, record recovery time/data loss, reconcile remote jobs before restarting workers and retain a rollback database before launch.

Migration rollback is not backup recovery. The Registry migration refuses downgrade while providerless customer nodes exist; it never invents a provider or deletes customer records to satisfy the old schema.
