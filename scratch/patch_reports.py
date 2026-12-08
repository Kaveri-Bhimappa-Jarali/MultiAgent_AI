with open("backend/app/api/reports.py", "r", encoding="utf-8") as f:
    text = f.read()

if "get_analytics_report" not in text:
    text = "from app.services.analytics_service import get_analytics_report\n" + text
    endpoint = """
@router.get("/analytics")
def get_soc_analytics(time_range: str = "24h", db: Session = Depends(get_db)):
    \"\"\"Provides section 9.13 analytics and report dataset.\"\"\"
    return get_analytics_report(db, time_range=time_range)
"""
    text = text.replace('router = APIRouter(prefix="/reports", tags=["Reports"])',
                        'router = APIRouter(prefix="/reports", tags=["Reports"])\n' + endpoint)
    with open("backend/app/api/reports.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Updated reports.py with analytics endpoint")
else:
    print("Already present in reports.py")
