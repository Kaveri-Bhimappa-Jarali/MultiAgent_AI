filepath = "scripts/test_master_acceptance_suite.py"

with open(filepath, "r", encoding="utf-8") as f:
    c = f.read()

# Replace attacker_ip in Test 2
old_t2 = """    # -------------------------------------------------------------
    # TEST 2: Network Reconnaissance (Scenario A)
    # -------------------------------------------------------------
    print("[TEST 2] Ingesting Network Reconnaissance / Port Scan (Scenario A)...")
    attacker_ip = "192.168.56.20"
    victim_ip = "192.168.56.15" """

# Normalized search
c = c.replace('attacker_ip = "192.168.56.20"\n    victim_ip = "192.168.56.15"', 'attacker_ip = "10.10.10.55"\n    victim_ip = "10.10.10.15"')
c = c.replace('attacker_ip = "192.168.56.20"\r\n    victim_ip = "192.168.56.15"', 'attacker_ip = "10.10.10.55"\r\n    victim_ip = "10.10.10.15"')

with open(filepath, "w", encoding="utf-8") as f:
    f.write(c)
print("Updated Test 2 IPs.")
