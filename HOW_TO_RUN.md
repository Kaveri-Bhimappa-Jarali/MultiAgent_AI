# How to Run Multi-Agent AI SOC

A practical, step-by-step guide to running the **SOC Dashboard**, **Kali Attacker Console**, and **Victim Monitor**.

---

## 1. Prerequisites

Make sure you have:
- **Docker** & **Docker Compose** (for the Attacker & Victim containers)
- **Python 3.10+** (with `uvicorn`, `fastapi`, `sqlalchemy`, `httpx` installed in your Python environment)
- **Node.js 18+** & **npm** (for `soc-frontend`)

---

## 2. Quick Start (Docker Lab — Recommended)

This starts the **SOC Backend** (`:8000`), **SOC Dashboard** (`:5173`), **Lab Portal** (`:5180`), and the **Attacker** & **Victim** Docker containers.

### Step 1: Start the stack
From the project root:
```bash
./start-demo.sh
```

### Step 2: Create the SOC Admin password (first time or after clearing DB)
Open a **second terminal** in the project root and run:
```bash
./start-demo.sh --init-admin
```
Enter and confirm your passphrase for the `admin` user.
*(If `admin` already exists and you want to reset its password, run `./start-demo.sh --recover-admin`.)*

### Step 3: Get your URLs & portal credentials
```bash
./start-demo.sh --show-access
```
This prints:
- **SOC Dashboard:** `http://127.0.0.1:5173` (sign in with `admin` + the passphrase from Step 2)
- **Kali Attacker Console:** `http://<your-ip>:5180/lab/attacker` (use the `attacker` username/password printed by `--show-access`)
- **Victim Monitor:** `http://<your-ip>:5180/lab/victim` (use the `victim` username/password printed by `--show-access`)

### Step 4: Stop everything when done
```bash
./stop-demo.sh
```

---

## 3. Testing the End-to-End Attack, Detection & SOAR Flow

1. **Launch an attack** in the **Kali Attacker Console** (`/lab/attacker`):
   - Click any attack simulation (for example, **Invalid SSH user attempts** or **Private-network data movement**) or file transfer.
   - A **Kali Terminal** dialog pops up, runs the commands, streams telemetry to the SOC, and completes with `[EXIT 0]`.
2. **Watch the Victim Monitor** (`/lab/victim`):
   - Shows the live observed file transfer or simulated attack activity.
3. **Review & Block in the SOC Dashboard** (`http://127.0.0.1:5173`):
   - **Dashboard** updates **Event records**, **Open incidents**, and **High and critical incidents**.
   - When an incident needs human review (including low-confidence detections), a **side notification ping** slides in at the bottom-right—click **Approve** or open **Responses**.
4. **Verify IP Block Enforcement**:
   - After approving a `BLOCK_IP` action in **Responses**, return to the **Kali Attacker Console**.
   - A red **Firewall block active** banner appears. Clicking any attack opens the terminal and fails with **`BLOCKED` — `Network is unreachable (packet dropped by SOC firewall)`**.
5. **Unblock / Reset Blocks**:
   - In SOC **Responses**, click **Reset All Blocks** (top-right) or **Reset / Unblock** on an action.
   - Connectivity is immediately restored on the Attacker Console.

---

## 4. Clearing / Resetting the Database

To wipe all events, incidents, findings, and response blocks and start fresh:

```bash
./stop-demo.sh
rm -f ~/.local/state/multiagent-docker-lab/demo.db*
./start-demo.sh
```
Then recreate the admin password in a second terminal:
```bash
./start-demo.sh --init-admin
```

---

## 5. Other Ways to Run

### Physical 3-Machine LAN Lab
- **Fedora (SOC Backend + Dashboard):** `bash deploy/physical-lab/start-fedora.sh`
- **Windows (Victim):** open `deploy/physical-lab/start-windows.cmd`
- **Mac (Attacker/Demo):** `bash deploy/physical-lab/start-mac.command`

### Local Dev Mode (Backend + Vite HMR)
```bash
# Terminal 1 — Backend API
PYTHONPATH="$HOME/.venv/lib/python3.14/site-packages:backend" \
  "$HOME/.local/share/uv/python/cpython-3.14.4-linux-x86_64-gnu/bin/python" \
  -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload

# Terminal 2 — SOC Frontend
cd soc-frontend && npm run dev
```

### Run Automated Tests
```bash
# Backend tests
PYTHONPATH="$HOME/.venv/lib/python3.14/site-packages:backend" \
  "$HOME/.local/share/uv/python/cpython-3.14.4-linux-x86_64-gnu/bin/python" \
  -m pytest backend/tests -q

# Frontend unit tests
node --test soc-frontend/src/utils/correlationData.test.js
```
