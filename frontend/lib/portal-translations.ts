import type { Language } from "@/lib/i18n";
import { admin } from "@/lib/translations/de/admin";
import { ai } from "@/lib/translations/de/ai";
import { common } from "@/lib/translations/de/common";
import { compute } from "@/lib/translations/de/compute";
import { customer } from "@/lib/translations/de/customer";
import { infrastructure } from "@/lib/translations/de/infrastructure";
import { statuses } from "@/lib/translations/de/statuses";

const german: Record<string, string> = {
  "Command Center": "Kommandozentrale",
  "Service packages": "Servicepakete",
  Playground: "Modell testen",
  Overview: "Übersicht",
  Infrastructure: "Infrastruktur",
  Models: "Modelle",
  "API keys": "API-Schlüssel",
  Usage: "Nutzung",
  Billing: "Abrechnung",
  Support: "Support",
  Settings: "Einstellungen",
  Customers: "Kunden",
  Leads: "Anfragen",
  Providers: "Provider",
  "GPU nodes": "GPU-Nodes",
  Deployments: "Bereitstellungen",
  Monitoring: "Monitoring",
  Incidents: "Vorfälle",
  "Sign out": "Abmelden",
  "Customer portal": "Kundenportal",
  "CONTROL PLANE": "STEUERUNGSEBENE",
  "CUSTOMER PORTAL": "KUNDENPORTAL",
  "OPERATIONS / INTERNAL": "BETRIEB / INTERN",
  "YOUR INFRASTRUCTURE": "IHRE INFRASTRUKTUR",
  "Loading your workspace…": "Arbeitsbereich wird geladen…",
  "Loading…": "Wird geladen…",
  "Save record": "Eintrag speichern",
  "Saving…": "Wird gespeichert…",
  "Your infrastructure": "Ihre Infrastruktur",
  "Your assigned nodes, active model plans, and operational status.":
    "Ihre zugewiesenen Nodes, Modellpläne und der Betriebsstatus.",
  Organizations: "Organisationen",
  "Open incidents": "Offene Vorfälle",
  "Your GPU nodes": "Ihre GPU-Nodes",
  "No GPU node has been assigned yet. Your infrastructure request will be reviewed first.":
    "Noch kein GPU-Node zugewiesen. Ihre Infrastrukturanfrage wird zuerst geprüft.",
  "Dedicated GPU nodes assigned to your organization.": "Dedizierte GPU-Nodes Ihrer Organisation.",
  "No GPU node is assigned yet.": "Noch kein GPU-Node zugewiesen.",
  "Models planned or deployed on your dedicated GPU nodes.":
    "Geplante oder bereitgestellte Modelle auf Ihren dedizierten GPU-Nodes.",
  "Model deployments": "Modellbereitstellungen",
  "No model deployment has been planned yet.": "Noch keine Modellbereitstellung geplant.",
  "API access": "API-Zugang",
  "API credentials are issued when your dedicated gateway is deployed and verified.":
    "API-Zugangsdaten werden nach Bereitstellung und Prüfung Ihres Gateways ausgegeben.",
  "Gateway credentials": "Gateway-Zugangsdaten",
  "No connected gateway or API credentials yet. RheinCompute will deliver credentials securely after deployment.":
    "Noch kein Gateway oder API-Zugang verbunden. RheinCompute übermittelt die Zugangsdaten nach der Bereitstellung sicher.",
  "Gateway usage will appear when your deployment is connected.":
    "Die Gateway-Nutzung erscheint nach Verbindung Ihrer Bereitstellung.",
  "Usage data": "Nutzungsdaten",
  "Provider costs and managed-service fees are shown separately.":
    "Provider-Kosten und Betreuungsgebühren werden getrennt ausgewiesen.",
  Invoices: "Rechnungen",
  "No invoices have been issued yet.": "Noch keine Rechnungen ausgestellt.",
  "Send an infrastructure or operations request from your portal.":
    "Senden Sie eine Infrastruktur- oder Betriebsanfrage aus Ihrem Portal.",
  "Your requests": "Ihre Anfragen",
  "No support requests yet.": "Noch keine Supportanfragen.",
  Organization: "Organisation",
  Subject: "Betreff",
  "How can we help?": "Wie können wir helfen?",
  "Send request": "Anfrage senden",
  "Your support request was saved.": "Ihre Supportanfrage wurde gespeichert.",
  "Your account and organization details.": "Ihre Konto- und Organisationsdaten.",
  Account: "Konto",
  Name: "Name",
  Email: "E-Mail",
  "Infrastructure control": "Infrastruktursteuerung",
  "Live records from the RheinCompute management database.":
    "Aktuelle Einträge aus der RheinCompute-Verwaltungsdatenbank.",
  "New requests": "Neue Anfragen",
  Operations: "Betrieb",
  "Review new requests": "Neue Anfragen prüfen",
  "Register a GPU node": "GPU-Node registrieren",
  "Plan a deployment": "Bereitstellung planen",
  "Organizations with access to RheinCompute infrastructure.":
    "Organisationen mit Zugang zur RheinCompute-Infrastruktur.",
  "No organizations registered yet.": "Noch keine Organisation registriert.",
  "Infrastructure requests": "Infrastrukturanfragen",
  "Every submitted quote request is stored here for review.":
    "Jede Angebotsanfrage wird hier zur Prüfung gespeichert.",
  Requests: "Anfragen",
  "No infrastructure requests received yet.": "Noch keine Infrastrukturanfragen erhalten.",
  "GPU capacity partners recorded in the management system.": "Erfasste Partner für GPU-Kapazität.",
  "Provider directory": "Provider-Verzeichnis",
  "No GPU provider registered yet.": "Noch kein GPU-Provider registriert.",
  "Dedicated servers assigned to a single customer organization.":
    "Dedizierte Server, die jeweils einem Kunden zugewiesen sind.",
  "Registered nodes": "Registrierte Nodes",
  "No GPU nodes registered yet.": "Noch keine GPU-Nodes registriert.",
  "Plan model deployments against customer-owned GPU nodes. Execution begins only after a real node is enrolled.":
    "Planen Sie Modellbereitstellungen auf Kunden-GPU-Nodes. Die Ausführung beginnt erst nach Verbindung eines realen Nodes.",
  "Deployment records": "Bereitstellungsdaten",
  "No deployments planned yet.": "Noch keine Bereitstellung geplant.",
  "Registered node state and private telemetry connection status.":
    "Registrierter Node-Status und private Telemetrieverbindung.",
  Telemetry: "Telemetrie",
  Nodes: "Nodes",
  "No GPU nodes to monitor yet.": "Noch keine GPU-Nodes für das Monitoring.",
  "Provider expenses, network/storage costs, and managed service fees stay separate.":
    "Provider-, Netzwerk-/Speicher- und Betreuungsgebühren bleiben getrennt.",
  "Invoice records": "Rechnungsdaten",
  "No invoice records yet.": "Noch keine Rechnungsdaten.",
  "Operational issues recorded by customer and node.": "Betriebsprobleme nach Kunde und Node erfasst.",
  "Incident records": "Vorfallsdaten",
  "No incidents recorded.": "Keine Vorfälle erfasst.",
  "Customer support": "Kundensupport",
  "Requests submitted from customer portals.": "Anfragen aus den Kundenportalen.",
  "Support requests": "Supportanfragen",
  "No support requests received yet.": "Noch keine Supportanfragen erhalten.",
  "Administrator identity and deployment boundaries.": "Administratoridentität und Bereitstellungsgrenzen.",
  Administrator: "Administrator",
  new: "Neu",
  reviewing: "In Prüfung",
  proposal: "Angebot",
  closed: "Abgeschlossen",
  planned: "Geplant",
  provisioning: "In Vorbereitung",
  running: "Läuft",
  offline: "Offline",
  open: "Offen",
  draft: "Entwurf",
  issued: "Ausgestellt",
  void: "Storniert",
};

Object.assign(german, {
  pending: "Ausstehend",
  preparing: "Wird vorbereitet",
  deploying: "Wird bereitgestellt",
  "health check": "Funktionsprüfung",
  stopping: "Wird gestoppt",
  stopped: "Gestoppt",
  failed: "Fehlgeschlagen",
  degraded: "Beeinträchtigt",
  ready: "Vorbereitet",
  suspended: "Gesperrt",
  suspending: "Sperrung läuft",
  active: "Aktiv",
  resolved: "Behoben",
  succeeded: "Erfolgreich",
  queued: "In Warteschlange",
  "verification required": "Prüfung erforderlich",
  "Active GPU nodes": "Aktive GPU-Nodes",
  "Active deployments": "Aktive Bereitstellungen",
  "Pending leads": "Offene Anfragen",
  "Failed deployment jobs": "Fehlgeschlagene Bereitstellungen",
});

// Area dictionaries add to the original portal entries; keys are the English source text.
Object.assign(german, common, statuses, customer, admin, infrastructure, compute, ai);

export function portalText(language: Language, value: string) {
  return language === "de" ? german[value] || value : value;
}
