"""Parse Linux audit event groups into host telemetry, never network ML features.

Uses audit serial + host for stable identity and retains the original records,
PID/PPID, executable and arguments. Numeric UIDs stay numeric (no invented user).
"""
import hashlib
import json
import re
from datetime import datetime, timezone

_HEADER = re.compile(r'type=(\w+).*?msg=audit\((\d+(?:\.\d+)?):(\d+)\)')
_FIELDS = re.compile(r'(\w+)=("(?:[^"\\]|\\.)*"|\S+)')


def _decode(value):
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    # Audit encodes unquoted string fields in hexadecimal.
    if len(value) % 2 == 0 and re.fullmatch(r'[0-9A-Fa-f]+', value):
        try:
            return bytes.fromhex(value).decode('utf-8')
        except (ValueError, UnicodeError):
            pass
    return value


class AuditParser:
    def __init__(self, host):
        self.host = host
        self.groups = {}

    def feed(self, line):
        match = _HEADER.search(line)
        if not match:
            return []
        kind, timestamp, serial = match.groups()
        key = (timestamp, serial)
        group = self.groups.setdefault(key, [])
        group.append((kind, line.strip()))
        output = []
        if kind == 'EOE':
            event = self._finish(key)
            if event:
                output.append(event)
        # Bound buffering even when EOE is missing.
        if len(self.groups) > 256:
            event = self._finish(next(iter(self.groups)))
            if event:
                output.append(event)
        return output

    def flush(self):
        return [event for key in list(self.groups) if (event := self._finish(key))]

    def _finish(self, key):
        records = self.groups.pop(key)
        syscall, args, paths = {}, {}, []
        for kind, line in records:
            fields = dict(_FIELDS.findall(line))
            if kind == 'SYSCALL':
                syscall = fields
            elif kind == 'EXECVE':
                args.update({int(k[1:]): _decode(v) for k, v in fields.items() if re.fullmatch(r'a\d+', k)})
            elif kind == 'PATH' and fields.get('name'):
                paths.append(_decode(fields['name']))
        if not syscall or not (args or paths):
            return None
        executable = _decode(syscall.get('exe', '')) or None
        uid = syscall.get('auid')
        if uid in (None, '4294967295', '-1'):
            uid = syscall.get('uid')
        raw = {'audit_serial': key[1], 'pid': syscall.get('pid'), 'ppid': syscall.get('ppid'),
               'uid': uid, 'success': syscall.get('success'), 'executable': executable,
               'paths': paths, 'records': [line for _, line in records]}
        digest = hashlib.sha256(f'{self.host}|{key[0]}|{key[1]}'.encode()).hexdigest()[:24]
        return {'event_id': f'EVT-AUDIT-{digest}',
                'timestamp': datetime.fromtimestamp(float(key[0]), timezone.utc).isoformat(),
                'event_type': 'process_execution' if args else 'file_access',
                'process_id': int(syscall['pid']) if syscall.get('pid', '').isdigit() else None,
                'parent_process_id': int(syscall['ppid']) if syscall.get('ppid', '').isdigit() else None,
                'normalized_fields': {k: v for k, v in raw.items() if k != 'records'},
                'severity': 'INFO', 'host': self.host,
                'username': f'uid:{uid}' if uid else None,
                'process_name': executable.rsplit('/', 1)[-1] if executable else None,
                'command_line': ' '.join(args[i] for i in sorted(args)) if args else None,
                'file_path': paths[0] if paths and not args else None,
                'file_action': 'AUDIT_SYSCALL_SUCCESS' if syscall.get('success') == 'yes' else 'AUDIT_SYSCALL_FAILED',
                'collector_source': 'auditd', 'raw_payload': json.dumps(raw)}
