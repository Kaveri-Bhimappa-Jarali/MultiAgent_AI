import importlib.util
from pathlib import Path
import socket
import struct

spec = importlib.util.spec_from_file_location('guest_packet_test', Path(__file__).resolve().parents[2] / 'virtual-lab/guest-agent/vm_telemetry_collector.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def frame(protocol, flags=2, source='10.0.0.12', destination='10.0.0.11'):
    ethernet = b'\0' * 12 + b'\x08\x00'
    ip = struct.pack('!BBHHHBBH4s4s', 0x45, 0, 40, 0, 0, 64, protocol, 0, socket.inet_aton(source), socket.inet_aton(destination))
    tcp = struct.pack('!HHIIBBHHH', 50000, 80, 0, 0, 0x50, flags, 0, 0, 0)
    udp = struct.pack('!HHHH', 50000, 9999, 8, 0)
    return ethernet + ip + (tcp if protocol == 6 else udp)


def test_observes_short_tcp_and_udp_but_excludes_other_peers(monkeypatch):
    monkeypatch.setenv('SOC_NETWORK_PEER_IP', '10.0.0.12')
    monkeypatch.setattr(guest.VMGuestCollector, '_get_local_ip', lambda _: '10.0.0.11')
    collector = guest.VMGuestCollector()
    assert collector._parse_network_packet(frame(6))[3:5] == (80, 'TCP')
    assert collector._parse_network_packet(frame(17))[3:5] == (9999, 'UDP')
    assert collector._parse_network_packet(frame(6, flags=0x12)) is None
    assert collector._parse_network_packet(frame(6, source='10.0.0.99')) is None
    assert collector._parse_network_packet(frame(6, destination='10.0.0.99')) is None
    assert collector._parse_network_packet(b'short') is None


def test_victim_file_response_evidence(monkeypatch):
    monkeypatch.setenv("SOC_NODE_IP", "192.0.2.2")
    collector = guest.VMGuestCollector()

    def observe(method="GET", folder="confidential", status=200, size=74):
        line = (f'192.0.2.3 - - [28/Nov/2026:11:00:00 +0530] "{method} '
                f'/demo-data/{folder}/report.txt HTTP/1.1" {status} {size} "-" "Browser"')
        return collector._parse_nginx_line(line)

    event = observe()
    assert (event["source_ip"], event["destination_ip"]) == ("192.0.2.2", "192.0.2.3")
    assert event["file_path"] == "/demo-data/confidential/report.txt"
    assert event["severity"] == observe(folder="credentials")["severity"] == "HIGH"
    assert observe(folder="public")["severity"] == "LOW"
    assert observe(status=206)["event_type"] == "file_transfer"
    for other in (observe("HEAD"), observe(status=404), observe(size=0), observe(folder="other")):
        assert other["event_type"] != "file_transfer"


def test_non_linux_collectors_use_configured_web_log(monkeypatch, tmp_path):
    log = tmp_path / "access.log"
    log.touch()
    monkeypatch.setenv("SOC_NODE_IP", "192.0.2.2")
    monkeypatch.setenv("SOC_TELEMETRY_ONLY", "1")
    monkeypatch.setenv("SOC_WEB_ACCESS_LOG", str(log))
    monkeypatch.setenv("SOC_NETWORK_PEER_IP", "192.0.2.3")
    for platform_name in ("darwin", "win32"):
        monkeypatch.setattr(guest.sys, "platform", platform_name)
        collector = guest.VMGuestCollector(log_path=str(tmp_path / "missing-auth.log"))
        assert list(collector.telemetry_sources()) == ["nginx_access"]
