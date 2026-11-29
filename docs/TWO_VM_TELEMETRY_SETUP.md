# Two-VM telemetry setup and acceptance

The default `virtual-lab/Vagrantfile` provisions exactly **victim** (`192.168.56.10`, registered as `vm-endpoint-01`) and **attacker** (`192.168.56.20`). The SOC backend runs on the host at `192.168.56.1:8000`. Older server/endpoint/attacker topologies are historical. Existing VM registrations are preserved; remove obsolete registrations manually only after checking their retained evidence.

Run `vagrant validate` and `vagrant up victim attacker` from `virtual-lab` on a host with VirtualBox/Vagrant. Package provisioning needs network access; restrict test activity to the private lab interface. These commands have not been executed by the repository audit.

On the victim, use `ip -br address` and `ip route get 192.168.56.20` to identify the actual private interface. Confirm visibility with a small capture on that interface before testing. Do not assume `eth0`. Configure `SOC_NETWORK_INTERFACE` and `SOC_NETWORK_PEER_IP` for the guest packet collector according to its environment options. The lightweight packet collector emits partial flow statistics, **not** a full 78-feature CICFlowMeter vector; use the saved model's actual feature contract and collector-specific preprocessing.

Host records follow a separate parser and authenticated `/api/vm/telemetry` path. `guest-agent/audit_parser.py` groups SYSCALL/EXECVE/PATH records by audit timestamp/serial, retains original records and PID/PPID, and emits process/file events. The guest daemon tails `SOC_AUDIT_LOG` (default `/var/log/audit/audit.log`) in addition to auth/sudo logs. It starts at the end of the current log so that enabling collection does not replay the entire historical log. Auditd permissions and configured rules are prerequisites, not evidence of backend delivery.

The default victim provisions audit rules for `execve` and `/var/lib/soc-lab`, a directory containing dummy data. Confirm them with `auditctl -l`. On other Linux distributions install auditd with the distribution package manager and apply equivalent rules. Authentication logs differ between Alpine (`/var/log/messages`) and Debian/Ubuntu (`/var/log/auth.log`); pass the correct log path as the guest daemon's fourth argument. Confirm syslog is running. Keep usernames as numeric `uid:` identities when audit records do not provide names.

Start the existing guest daemon on the victim with its registered ID/API key and the reachable host URL. Keep credentials out of command transcripts and screenshots. Copy both `vm_telemetry_collector.py` and `audit_parser.py` to the guest together. The backend verifies the guest credential before ingesting the batch.

Acceptance requires all of these observed links:

1. Generate one permitted request from attacker to victim. Confirm a victim-side packet/log record, collector send, persisted event ID/source identifier and dashboard event.
2. Generate bounded failed authentication using a dummy account. Confirm auth event, finding provenance and no claim of successful compromise.
3. Run a harmless process and read/write `/var/lib/soc-lab/dummy.txt` on the victim. Confirm audit serial, PID/PPID and event IDs in host events; verify Endpoint Agent sees the process/file records.
4. Replay the same source event ID and confirm event counts do not increase. Run a related sequence and confirm incident updates retain identity.
5. Capture `/api/health/system-and-sources`, relevant event/finding/incident IDs and dashboard screenshots, with timestamps. A ping or health response alone does not pass telemetry acceptance.
6. Keep dry-run enabled for response testing until an operator approves an exact registered dummy lab target. A command acknowledgement alone is not containment; require fresh real target-bound telemetry from the executing guest.

Automatic host isolation can break the telemetry channel. If post-action evidence cannot arrive, verification remains pending/inconclusive. General process auditing does not establish complete endpoint coverage, and missing input must be shown explicitly.

For a two-VM response demonstration, explicitly configure `LAB_RESPONSE_VM_ID=vm-endpoint-01` and `LAB_RESPONSE_ALLOWED_IPS` to the exact authorized attacker IP. Empty settings leave this path disabled. An approved BLOCK_IP is dispatched to the victim; the guest separately runs `iptables -C` (or `ip6tables -C`) after the command and reports the authenticated target-specific state check. This can verify that the deny rule exists without requiring a third gateway VM. Rule existence verifies the configured action's state, not every possible attack route. Account disabling still requires a suitable identity connector.
