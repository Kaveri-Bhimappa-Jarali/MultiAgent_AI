filepath = "scripts/test_master_acceptance_suite.py"

with open(filepath, "r", encoding="utf-8") as f:
    c = f.read()

c = c.replace("collector_source=", "source_identifier=")

with open(filepath, "w", encoding="utf-8") as f:
    f.write(c)
print("Updated collector_source to source_identifier in test suite.")
