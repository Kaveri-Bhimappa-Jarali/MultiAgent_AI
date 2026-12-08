import re

with open("backend/app/services/llm_service.py", "r", encoding="utf-8") as f:
    c = f.read()

c = c.replace("timeout=8.0", "timeout=1.0")

with open("backend/app/services/llm_service.py", "w", encoding="utf-8") as f:
    f.write(c)
print("Updated llm_service.py timeout.")
