with open("backend/app/agents/orchestrator.py", "r", encoding="utf-8") as f:
    text = f.read()

target = 'corr_context["window_seconds"] = 900'
replacement = 'corr_context["window_seconds"] = getattr(settings, "CORRELATION_WINDOW_SECONDS", 900)'

if target in text:
    text = text.replace(target, replacement)
    with open("backend/app/agents/orchestrator.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Updated orchestrator.py with dynamic window_seconds")
else:
    print("Already updated or target not found")
