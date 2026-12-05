#!/usr/bin/env python3
"""netdoctor - a layered "no internet" troubleshooter for IT support.

Learning project. It follows the same order a support engineer uses on a call:
  1. Does this PC have an IP address?
  2. Can it reach the default gateway (router)?
  3. Can it reach the internet by IP address (no DNS involved)?
  4. Can it resolve names (DNS)?
  5. Can it open a website (HTTPS)?
The first layer that fails points to the likely cause.

Only the Python standard library is used. Works on Windows and Linux.
"""
import argparse
import datetime
import platform
import re
import socket
import subprocess
import sys
import urllib.request

PUBLIC_IP = "8.8.8.8"      # used to test internet without DNS
TEST_NAME = "example.com"  # used to test DNS
TEST_URL = "https://example.com"

# What to tell the user / write in the ticket when a layer fails first.
ADVICE = {
    "ip": "No usable IP address. Check cable or Wi-Fi, then renew the lease "
          "(Windows: ipconfig /release then /renew. Linux: nmcli device reapply).",
    "gateway": "IP is fine but the router does not answer. Check the cable/Wi-Fi "
               "signal, restart the router, and confirm the gateway address is correct.",
    "internet": "Router answers but the internet is unreachable. Likely an ISP or "
                "WAN problem. Check the router WAN light and call the ISP.",
    "dns": "Internet works by IP but names do not resolve. Likely a DNS problem. "
           "Try another DNS server (for example 8.8.8.8) and flush the cache "
           "(Windows: ipconfig /flushdns).",
    "https": "DNS works but the website does not load. Check proxy settings, "
             "firewall rules, and the system date/time (bad time breaks HTTPS).",
}

LAYERS = [
    ("ip", "1. Local IP address"),
    ("gateway", "2. Default gateway"),
    ("internet", "3. Internet by IP (no DNS)"),
    ("dns", "4. DNS name lookup"),
    ("https", "5. HTTPS website"),
]


def local_ip():
    """Return this PC's LAN IP, or None. A UDP connect sends no packet."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((PUBLIC_IP, 80))
        ip = s.getsockname()[0]
        return None if ip.startswith("169.254.") or ip == "0.0.0.0" else ip
    except OSError:
        return None
    finally:
        s.close()


def default_gateway():
    """Find the default gateway on Linux or Windows."""
    try:
        if platform.system() == "Windows":
            out = subprocess.run(["route", "print", "-4", "0.0.0.0"],
                                 capture_output=True, text=True, timeout=10).stdout
            m = re.search(r"0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)", out)
            return m.group(1) if m else None
        with open("/proc/net/route") as f:
            for line in list(f)[1:]:
                p = line.split()
                if p[1] == "00000000":  # destination 0.0.0.0 = default route
                    h = p[2]
                    return ".".join(str(int(h[i:i + 2], 16)) for i in (6, 4, 2, 0))
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def ping(host):
    flag = "-n" if platform.system() == "Windows" else "-c"
    try:
        r = subprocess.run(["ping", flag, "1", host], capture_output=True, timeout=8)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def tcp_open(host, port, timeout=2.0):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def run_checks(simulate=None):
    """Run each layer in order. `simulate` fakes a failure for demos/training."""
    results = []
    ip = local_ip()
    gw = default_gateway()

    def add(key, ok, detail):
        results.append((key, ok, detail))

    # Simulated faults make every layer from that point on fail, like a real fault would.
    order = [k for k, _ in LAYERS]
    broken_from = order.index(simulate) if simulate else None

    def forced_fail(key):
        return broken_from is not None and order.index(key) >= broken_from

    add("ip", bool(ip) and not forced_fail("ip"), ip or "none")
    net_ok = not forced_fail("internet") and (tcp_open(PUBLIC_IP, 53) or ping(PUBLIC_IP))
    gw_ok = bool(gw) and not forced_fail("gateway") and ping(gw)
    gw_note = gw or "not found"
    if bool(gw) and not forced_fail("gateway") and not gw_ok and net_ok:
        # Many routers drop ping on purpose. If the internet works through it, it is fine.
        gw_ok, gw_note = True, f"{gw} (no ping reply, router blocks ping, but traffic passes)"
    add("gateway", gw_ok, gw_note)
    add("internet", net_ok, PUBLIC_IP)
    try:
        if forced_fail("dns"):
            raise OSError("simulated")
        resolved = socket.gethostbyname(TEST_NAME)
        add("dns", True, f"{TEST_NAME} -> {resolved}")
    except OSError:
        add("dns", False, f"{TEST_NAME} did not resolve")
    try:
        if forced_fail("https"):
            raise OSError("simulated")
        with urllib.request.urlopen(TEST_URL, timeout=6) as resp:
            add("https", resp.status == 200, f"{TEST_URL} -> HTTP {resp.status}")
    except Exception:
        add("https", False, f"{TEST_URL} failed")
    return results


def first_failure(results):
    for key, ok, _ in results:
        if not ok:
            return key
    return None


def print_report(results, simulate=None):
    names = dict(LAYERS)
    print(f"netdoctor  {datetime.datetime.now():%Y-%m-%d %H:%M}  "
          f"{platform.system()}  host={socket.gethostname()}")
    if simulate:
        print(f"[SIMULATED FAULT: {simulate}  (training mode, not a real network fault)]")
    print("-" * 60)
    for key, ok, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {names[key]:<28} {detail}")
    print("-" * 60)
    bad = first_failure(results)
    if bad is None:
        print("RESULT: all layers pass. The network looks healthy.")
    else:
        print(f"RESULT: first failing layer = {names[bad]}")
        print("NEXT STEP: " + ADVICE[bad])


def ticket_note(results, simulate=None):
    """Plain-text note to paste into a helpdesk ticket."""
    names = dict(LAYERS)
    bad = first_failure(results)
    lines = ["Network troubleshooting note",
             f"Date: {datetime.datetime.now():%Y-%m-%d %H:%M}",
             f"Host: {socket.gethostname()} ({platform.system()})"]
    if simulate:
        lines.append(f"(Training run with simulated fault: {simulate})")
    lines.append("Checks:")
    for key, ok, detail in results:
        lines.append(f"- {names[key]}: {'OK' if ok else 'FAILED'} ({detail})")
    if bad:
        lines.append(f"Likely cause: {names[bad]} failed first.")
        lines.append("Action: " + ADVICE[bad])
    else:
        lines.append("Likely cause: none found, network healthy.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Layered network troubleshooter.")
    ap.add_argument("--simulate", choices=[k for k, _ in LAYERS],
                    help="fake a failure at this layer (for training and demos)")
    ap.add_argument("--ticket", action="store_true", help="also print a ticket note")
    a = ap.parse_args(argv)

    res = run_checks(a.simulate)
    print_report(res, a.simulate)
    if a.ticket:
        print("\n===== ticket note =====")
        print(ticket_note(res, a.simulate))
    return 0 if first_failure(res) is None else 1


if __name__ == "__main__":
    sys.exit(main())
