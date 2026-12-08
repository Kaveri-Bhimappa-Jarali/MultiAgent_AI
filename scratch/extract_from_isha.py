import subprocess

files_to_copy = [
    "backend/app/services/system_health_service.py",
    "backend/app/services/analytics_service.py",
    "scripts/start_vm_tunnels.ps1",
    "soc-frontend/src/pages/AttackSimulation.jsx"
]

for file_path in files_to_copy:
    print(f"Extracting {file_path} from branch Isha...")
    res = subprocess.run(["git", "show", f"Isha:{file_path}"], capture_output=True, text=True, encoding="utf-8")
    if res.returncode == 0:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(res.stdout)
        print(f"Successfully extracted {file_path} ({len(res.stdout)} chars)")
    else:
        print(f"Error extracting {file_path}: {res.stderr}")
