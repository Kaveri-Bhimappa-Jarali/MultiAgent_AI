with open("backend/app/api/virtual_lab.py", "r", encoding="utf-8") as f:
    text = f.read()

target = '''        command_to_run = (
            "iptables -I INPUT -i lo -j ACCEPT; "
            f"iptables -I INPUT -s {settings.SOC_HOST_IP} -j ACCEPT; "
            "iptables -P INPUT DROP; iptables -P FORWARD DROP"
        )'''

replacement = '''        command_to_run = (
            "iptables -I INPUT -i lo -j ACCEPT; "
            "iptables -I INPUT -p tcp --dport 22 -j ACCEPT; "
            "iptables -I INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT; "
            f"iptables -I INPUT -s {settings.SOC_HOST_IP} -j ACCEPT; "
            "iptables -P INPUT DROP; iptables -P FORWARD DROP"
        )'''

if target in text:
    text = text.replace(target, replacement)
    with open("backend/app/api/virtual_lab.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Updated virtual_lab.py isolation command")

with open("backend/app/services/response_service.py", "r", encoding="utf-8") as f:
    resp_text = f.read()

resp_target = 'command_to_run = f"iptables -I INPUT -i lo -j ACCEPT; iptables -I INPUT -s {settings.SOC_HOST_IP} -j ACCEPT; iptables -P INPUT DROP; iptables -P FORWARD DROP"'
resp_replacement = 'command_to_run = f"iptables -I INPUT -i lo -j ACCEPT; iptables -I INPUT -p tcp --dport 22 -j ACCEPT; iptables -I INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT; iptables -I INPUT -s {settings.SOC_HOST_IP} -j ACCEPT; iptables -P INPUT DROP; iptables -P FORWARD DROP"'

if resp_target in resp_text:
    resp_text = resp_text.replace(resp_target, resp_replacement)
    with open("backend/app/services/response_service.py", "w", encoding="utf-8") as f:
        f.write(resp_text)
    print("Updated response_service.py isolation command")
