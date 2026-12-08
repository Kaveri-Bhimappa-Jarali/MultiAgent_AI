with open("backend/app/api/health_monitor.py", "r", encoding="utf-8") as f:
    text = f.read()

if "system-and-sources" not in text:
    import_add = """from sqlalchemy.orm import Session
from app.database import get_db
from app.services.system_health_service import get_system_and_sources_health
"""
    endpoint_code = """
@router.get("/system-and-sources")
def get_system_and_sources_health_endpoint(db: Session = Depends(get_db)):
    \"\"\"Provides Section 9.14 System and Data Source Health dataset.\"\"\"
    return get_system_and_sources_health(db)
"""
    text = import_add + text
    text = text.replace('router = APIRouter(prefix="/health", tags=["Monitoring & Collectors Health"])',
                        'router = APIRouter(prefix="/health", tags=["Monitoring & Collectors Health"])\n' + endpoint_code)
    with open("backend/app/api/health_monitor.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Updated health_monitor.py with system-and-sources endpoint")
else:
    print("Already present in health_monitor.py")
