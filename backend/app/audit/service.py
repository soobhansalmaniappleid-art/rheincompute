from app.core.models import AuditLog


def record(db, actor, action: str, subject_type: str, subject_id):
    db.add(AuditLog(actor_id=actor.id, action=action, subject_type=subject_type, subject_id=str(subject_id)))
