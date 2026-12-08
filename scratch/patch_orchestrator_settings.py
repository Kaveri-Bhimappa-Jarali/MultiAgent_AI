with open("backend/app/agents/orchestrator.py", "r", encoding="utf-8") as f:
    text = f.read()

if "from app.config import settings" not in text:
    text = text.replace("from sqlalchemy.orm import Session", "from sqlalchemy.orm import Session\nfrom app.config import settings")
    with open("backend/app/agents/orchestrator.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Added settings import to orchestrator.py")
else:
    print("Already present")
