"""Customer emails about prepaid credit: low balance, credit stops and confirmed top-ups."""
from decimal import Decimal

from sqlalchemy import select

from app.compute import credits
from app.core.models import ComputeInstance, Membership, Organization, User, now
from app.notifications import mail

# Warn once the remaining credit covers less than this many hours at the current spend.
LOW_CREDIT_HOURS = 24
LOW_CREDIT_MINIMUM_EUR = Decimal("5")
SIGNATURE = "\n\n— RheinCompute · https://rheincompute.de/dashboard/credits"


def _recipients(db, organization_id):
    return list(db.scalars(select(User.email).join(Membership, Membership.user_id == User.id)
                           .where(Membership.organization_id == organization_id)))


def _send(db, organization_id, subject, body):
    for email in _recipients(db, organization_id):
        mail.queue(db, email, subject, body + SIGNATURE)


def check_low_credit(db, organization_id):
    """Emails once when credit runs low; re-arms after the balance recovers."""
    organization = db.get(Organization, organization_id)
    rate = sum((item.hourly_price_eur for item in db.scalars(select(ComputeInstance).where(
        ComputeInstance.organization_id == organization_id, ComputeInstance.status == "running"))), Decimal(0))
    balance = credits.balance(db, organization_id)
    threshold = max(LOW_CREDIT_MINIMUM_EUR, rate * LOW_CREDIT_HOURS)
    if rate > 0 and balance < threshold and organization.low_credit_notified_at is None:
        hours = int(balance / rate)
        _send(db, organization_id, "RheinCompute: prepaid credit is running low / Guthaben wird knapp",
              f"Your credit of €{balance:.2f} lasts about {hours} hours at the current GPU spend of €{rate:.2f}/hour. "
              "Running instances stop automatically when it runs out.\n\n"
              f"Ihr Guthaben von {balance:.2f} € reicht bei den aktuellen GPU-Kosten von {rate:.2f} €/Stunde noch etwa "
              f"{hours} Stunden. Laufende Instanzen stoppen automatisch, wenn es aufgebraucht ist.")
        organization.low_credit_notified_at = now()
    elif balance >= threshold and organization.low_credit_notified_at is not None:
        organization.low_credit_notified_at = None


def instance_stopped(db, item):
    _send(db, item.organization_id, f"RheinCompute: {item.name} stopped / gestoppt",
          f"Your GPU instance {item.name} was stopped because the prepaid credit was used up. "
          "Add credit and create a new instance to continue.\n\n"
          f"Ihre GPU-Instanz {item.name} wurde gestoppt, weil das Prepaid-Guthaben aufgebraucht war. "
          "Laden Sie Guthaben auf und erstellen Sie eine neue Instanz, um fortzufahren.")


def topup_confirmed(db, organization_id, amount):
    _send(db, organization_id, "RheinCompute: credit added / Guthaben aufgeladen",
          f"€{amount:.2f} was added to your prepaid credit. New balance: €{credits.balance(db, organization_id):.2f}.\n"
          "This is a payment confirmation, not an invoice.\n\n"
          f"{amount:.2f} € wurden Ihrem Prepaid-Guthaben gutgeschrieben. Neuer Saldo: "
          f"{credits.balance(db, organization_id):.2f} €.\nDies ist eine Zahlungsbestätigung, keine Rechnung.")
