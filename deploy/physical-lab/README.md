# Physical SOC demo

Use the same Wi-Fi LAN for all three machines. The launchers default to these addresses.

| Machine | Address | Role |
| --- | --- | --- |
| Fedora | `10.177.83.173` | SOC backend and dashboard |
| Windows | `10.177.83.174` | Victim |
| Mac | `10.177.83.84` | Demo browser and workstation collector |

Stop the old backend, dashboard, collectors and Mac Nginx once before switching. Copy this checkout to Windows and Mac with the latest launcher and collector source. Keep the Fedora `.env`, databases, collector buffers and keys on Fedora. The workstations need Python 3.10+ and can run directly from the copied project folder.

## Start the three machines

**Fedora** from the repository folder

```bash
bash deploy/physical-lab/start-fedora.sh
```

Open `http://127.0.0.1:5173` on Fedora. The launcher starts both services and prints a Windows key and a Mac key. It reuses the same keys on subsequent runs and stores this demo's data in `~/soc-physical-lab/soc.db`.

**Windows** open `deploy/physical-lab/start-windows.cmd` in the copied folder. A local browser page opens. Paste the Windows key and click **Connect**. The page confirms the Fedora heartbeat. Windows creates the synthetic files under `soc-physical-lab/victim/demo-data` and serves them on port 8080.

**Mac** open `deploy/physical-lab/start-mac.command` in the copied folder. If Finder cannot launch it, run `bash deploy/physical-lab/start-mac.command` from the copied project folder. Paste the Mac key in the local browser page and click **Connect**. The page shows the Windows victim's heartbeat status and displays the synthetic-file controls once both workstations are connected.

The setup pages listen only on each machine's loopback interface. Each launcher saves the key in that machine's user folder after Fedora acknowledges it. An existing `SOC_VM_KEY` environment variable also works. Start with `--replace-key` to enter a new key. Keep the launcher windows open.

If Wi-Fi changes the addresses, pass matching `--soc-ip`, `--victim-ip`, and `--attacker-ip` options to the launchers. The Mac needs access to Windows port 8080. If Windows Firewall prompts, allow Python on the private lab network. Both workstations need access to Fedora port 8000.

## Show the demo

Confirm **2 / 2 reporting** under **Lab Machines** on Fedora. On the Mac, open **Public brochure** and **Confidential report** on the demo page. Fedora's **Events** should show the two transfers. **Agents → Agent Findings** should show a high-severity finding for the confidential file. The Windows server serves only the bundled synthetic file contents and records the recipient IP and bytes sent. The file-transfer page accepts the configured Mac address and the Windows host's own address.
