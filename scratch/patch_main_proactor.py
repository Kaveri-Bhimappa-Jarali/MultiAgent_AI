with open("backend/app/main.py", "r", encoding="utf-8") as f:
    text = f.read()

win_proactor = """import sys
import asyncio

if sys.platform == "win32":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except Exception:
        pass

"""

if "WindowsProactorEventLoopPolicy" not in text:
    text = win_proactor + text

migration_import_old = "from app.services.database_migrations import ensure_event_processed_at_column"
migration_import_new = """from app.services.database_migrations import (
    ensure_event_processed_at_column,
    ensure_incident_event_unique_constraint,
    recalculate_incident_event_counts,
)"""

if migration_import_old in text:
    text = text.replace(migration_import_old, migration_import_new)

lifespan_call_old = "ensure_event_processed_at_column(engine)"
lifespan_call_new = """ensure_event_processed_at_column(engine)
    ensure_incident_event_unique_constraint(engine)
    recalculate_incident_event_counts(engine)"""

if lifespan_call_old in text and "ensure_incident_event_unique_constraint(engine)" not in text:
    text = text.replace(lifespan_call_old, lifespan_call_new)

with open("backend/app/main.py", "w", encoding="utf-8") as f:
    f.write(text)

print("Updated backend/app/main.py")
