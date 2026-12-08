with open("backend/app/models/incident.py", "r", encoding="utf-8") as f:
    text = f.read()

target = 'Index("idx_incident_event_seq", "incident_id", "sequence_order"),'
replacement = 'Index("idx_incident_event_seq", "incident_id", "sequence_order"),\n        UniqueConstraint("incident_id", "event_id", name="uq_incident_event"),'

if target in text and 'uq_incident_event' not in text:
    text = text.replace(target, replacement)
    with open("backend/app/models/incident.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Added UniqueConstraint to IncidentEvent")
else:
    print("Already present or target not found")
