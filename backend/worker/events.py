import json
from datetime import datetime
from app.core.models import DeploymentEvent, NodeActionEvent


def persist_task_events(path, job_id, *, session_factory, action=False):
    model = NodeActionEvent if action else DeploymentEvent
    with session_factory() as db, path.open(encoding="utf-8") as source:
        for index, line in enumerate(source):
            if index >= 2000:
                break
            try:
                event = json.loads(line)
                if event["status"] not in ("ok", "failed", "unreachable", "skipped") or not isinstance(event["task"], str):
                    continue
                timestamp = datetime.fromisoformat(event["created_at"])
                if timestamp.tzinfo is None:
                    continue
                db.add(model(job_id=job_id, phase="task:" + event["status"],
                             message=event["task"][:300], created_at=timestamp))
            except (ValueError, KeyError, TypeError):
                continue
        db.commit()
