filepath = "scripts/test_master_acceptance_suite.py"

with open(filepath, "r", encoding="utf-8") as f:
    c = f.read()

c = c.replace("engine = MultiAgentSOCEngine(db)", "soc_engine = MultiAgentSOCEngine(db)")
c = c.replace("engine.dispatch_event_driven_pipeline(", "soc_engine.dispatch_event_driven_pipeline(")

with open(filepath, "w", encoding="utf-8") as f:
    f.write(c)
print("Updated test_master_acceptance_suite.py to use soc_engine.")
