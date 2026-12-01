// Node registry, node detail tabs, metrics and Command Center.
export const infrastructure: Record<string, string> = {
  "ONE WORKLOAD / ANY INFRASTRUCTURE": "EIN WORKLOAD / JEDE INFRASTRUKTUR",
  "INFRASTRUCTURE / REGISTRY": "INFRASTRUKTUR / REGISTER",
  "INFRASTRUCTURE / NODE DETAIL": "INFRASTRUKTUR / NODE-DETAILS",
  "No nodes match this view.": "Keine Nodes entsprechen dieser Ansicht.",
  "Inference:": "Inferenz:",
  "Inference service:": "Inferenzdienst:",
  "· Disk": "· Datenträger",
  "Network RX": "Netzwerk RX",

  // Tabs
  Hardware: "Hardware",
  Metrics: "Metriken",
  Services: "Dienste",
  Logs: "Protokolle",
  Cost: "Kosten",
  Events: "Ereignisse",
  Configuration: "Konfiguration",
  "Security and Access": "Sicherheit und Zugang",
  Audit: "Audit",
  "Node sections": "Node-Bereiche",

  // Overview
  "Loading node…": "Node wird geladen…",
  "← Nodes": "← Nodes",
  "Customer infrastructure": "Kundeninfrastruktur",
  "Registered node": "Registrierter Node",
  "Node lifecycle": "Node-Lebenszyklus",
  "Last authenticated heartbeat:": "Letzter authentifizierter Heartbeat:",
  "Last successful inference check:": "Letzte erfolgreiche Inferenzprüfung:",
  "Latest hardware measurement:": "Letzte Hardwaremessung:",
  "— stale": "— veraltet",
  "Availability zone:": "Verfügbarkeitszone:",
  "No incidents recorded for this node.": "Für diesen Node sind keine Vorfälle erfasst.",

  // Hardware and services
  "Registered hardware": "Registrierte Hardware",
  "CPU cores ·": "CPU-Kerne ·",
  "Discovered hardware": "Erkannte Hardware",
  "No hardware inventory reported by the agent. Registered specifications are not a compatibility guarantee.":
    "Der Agent hat kein Hardwareinventar gemeldet. Registrierte Spezifikationen sind keine Kompatibilitätsgarantie.",
  "Last successful end-to-end inference probe:": "Letzte erfolgreiche End-to-End-Inferenzprüfung:",
  "Agent version:": "Agent-Version:",
  "· Discovery received:": "· Erkennung empfangen:",
  "Version unavailable": "Version nicht verfügbar",
  "Installed software does not establish GPU compatibility. Individual inference-service readings remain unknown without a verified source. An old successful probe is not current health evidence.":
    "Installierte Software belegt keine GPU-Kompatibilität. Einzelne Werte des Inferenzdienstes bleiben ohne geprüfte Quelle unbekannt. Eine alte erfolgreiche Prüfung ist kein Nachweis des aktuellen Zustands.",

  // Deployments
  "Latest 100 registered deployments": "Die letzten 100 registrierten Bereitstellungen",
  "No model deployment registered.": "Keine Modellbereitstellung registriert.",
  "Revision:": "Revision:",
  "Not pinned": "Nicht festgelegt",
  Context: "Kontext",
  "· Tensor parallel": "· Tensor-Parallelität",
  "· GPU allocation": "· GPU-Zuweisung",
  "GPU memory fraction": "GPU-Speicheranteil",
  "· Updated": "· Aktualisiert",

  // Cost
  "Node cost ·": "Node-Kosten ·",
  "Confirmed provider records:": "Bestätigte Provider-Datensätze:",
  "Recorded hourly estimate:": "Erfasste Stundenschätzung:",
  "Recorded monthly estimate:": "Erfasste Monatsschätzung:",
  ". No provider record does not mean infrastructure is free.":
    ". Ein fehlender Provider-Datensatz bedeutet nicht, dass die Infrastruktur kostenlos ist.",
  "Currency:": "Währung:",
  "(multi-currency conversion is unsupported)": "(Umrechnung mehrerer Währungen wird nicht unterstützt)",

  // Configuration and access
  "Ownership:": "Eigentum:",
  "Region:": "Region:",
  "· Zone:": "· Zone:",
  "Not deployed": "Nicht bereitgestellt",
  "Provider server ID:": "Provider-Server-ID:",
  Access: "Zugang",
  "Active agent credentials:": "Aktive Agent-Berechtigungen:",
  "· Last heartbeat:": "· Letzter Heartbeat:",
  "No shell access or infrastructure secrets are exposed here. Machine access can be revoked independently from inference API access.":
    "Hier werden weder Shell-Zugang noch Infrastrukturgeheimnisse offengelegt. Der Maschinenzugang kann unabhängig vom Inferenz-API-Zugang widerrufen werden.",
  "Private address:": "Private Adresse:",
  "· SSH user:": "· SSH-Benutzer:",
  "Manage model API keys ↗": "Modell-API-Schlüssel verwalten ↗",

  // Lifecycle
  "State change failed": "Statusänderung fehlgeschlagen",
  "Administrative lifecycle": "Administrativer Lebenszyklus",
  "This changes inventory policy; it does not stop or delete a service. Maintenance blocks new deployment jobs. Retiring requires stopped services and revoked agent credentials. The reason is visible in customer event history.":
    "Dies ändert die Inventarrichtlinie; ein Dienst wird weder gestoppt noch gelöscht. Wartung blockiert neue Bereitstellungsaufträge. Die Außerbetriebnahme erfordert gestoppte Dienste und widerrufene Agent-Berechtigungen. Der Grund ist im Ereignisverlauf des Kunden sichtbar.",
  "New lifecycle state": "Neuer Lebenszyklusstatus",
  "Review state change": "Statusänderung prüfen",
  "Change node lifecycle": "Node-Lebenszyklus ändern",
  "Record {state} for this node? Runtime changes require a separate approved operation.":
    "Status {state} für diesen Node erfassen? Laufzeitänderungen erfordern einen separat genehmigten Vorgang.",

  // Metrics
  "Measurement window": "Messzeitraum",
  Last: "Letzte",
  "Loading measurements…": "Messwerte werden geladen…",
  "No measurements available for this window. Missing data is not zero usage.":
    "Für diesen Zeitraum liegen keine Messwerte vor. Fehlende Daten bedeuten keine Nullnutzung.",
  "Source:": "Quelle:",
  "samples ·": "Messwerte ·",
  "Latest {count} samples only; the full window is not represented.":
    "Nur die letzten {count} Messwerte; der gesamte Zeitraum ist nicht abgebildet.",
  "All available samples in the selected window.": "Alle verfügbaren Messwerte im gewählten Zeitraum.",
  Observed: "Beobachtet",
  "Latest reading is stale.": "Der letzte Messwert ist veraltet.",
  "Latest reading is recent.": "Der letzte Messwert ist aktuell.",
  "GPU sensors · latest observed sample": "GPU-Sensoren · letzter beobachteter Messwert",
  "GPU sensor readings are unavailable.": "GPU-Sensorwerte sind nicht verfügbar.",
  "Utilization %": "Auslastung %",
  "VRAM used / total MiB": "VRAM belegt / gesamt MiB",
  "Temperature °C": "Temperatur °C",
  "Power W": "Leistung W",
  "Host resource history · measured percent": "Verlauf der Host-Ressourcen · gemessene Prozent",
};
