"""Bounded durable telemetry journal. No credentials are stored here."""
from datetime import datetime,timezone,timedelta
import json,os,sqlite3
from pathlib import Path


class Journal:
    def __init__(self,path,max_bytes=32*1024*1024):
        self.path=Path(path);self.path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.path)
        os.chmod(self.path,0o600);self.max_bytes=max_bytes
        self.db.execute("PRAGMA journal_mode=DELETE")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS samples (id TEXT PRIMARY KEY, observed_at TEXT NOT NULL, payload TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS stats (key TEXT PRIMARY KEY, value INTEGER NOT NULL)")
        self.db.execute("INSERT OR IGNORE INTO stats VALUES ('dropped',0)");self.db.commit()

    def add(self,sample):
        payload=json.dumps(sample,separators=(",",":"))
        cutoff=(datetime.now(timezone.utc)-timedelta(days=7)).isoformat()
        with self.db:
            expired=self.db.execute("DELETE FROM samples WHERE observed_at < ?",(cutoff,)).rowcount
            used=self.db.execute("SELECT coalesce(sum(length(payload)),0) FROM samples").fetchone()[0]
            dropped=expired
            if sample["observed_at"]<cutoff or len(payload.encode())>20000 or used+len(payload.encode())>self.max_bytes:
                dropped+=1
            else:
                self.db.execute("INSERT OR IGNORE INTO samples VALUES (?,?,?)",(sample["sample_id"],sample["observed_at"],payload))
            if dropped:
                self.db.execute("UPDATE stats SET value=value+? WHERE key='dropped'",(dropped,))
                print("Telemetry journal retention/buffer limit discarded %s sample(s); loss count retained"%dropped,flush=True)

    def pending(self,max_bytes=20000):
        result=[];size=0
        for row in self.db.execute("SELECT payload FROM samples ORDER BY observed_at,id LIMIT 10"):
            if size+len(row[0].encode())>max_bytes:break
            result.append(json.loads(row[0]));size+=len(row[0].encode())
        return result

    def acknowledge(self,ids):
        with self.db:self.db.executemany("DELETE FROM samples WHERE id=?",[(str(value),) for value in ids])

    def dropped(self):return self.db.execute("SELECT value FROM stats WHERE key='dropped'").fetchone()[0]
    def close(self):self.db.close()
