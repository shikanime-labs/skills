#!/usr/bin/env python3

import argparse
import datetime
import json
import os
import socket
import ssl
import subprocess
import tempfile
import urllib.error
import urllib.request

FILING_REPO = "shikanime-labs/manifests"
PROBE_TIMEOUT = 10
BATCH_LIMIT = 10


def run(command, check=True):
    result = subprocess.run(command, capture_output=True, check=check)
    stdout = result.stdout.decode("utf-8", errors="replace")
    stderr = result.stderr.decode("utf-8", errors="replace")
    if check and result.returncode != 0:
        raise RuntimeError(f"{command[0]} failed: {stderr.strip()}")
    return result.returncode, stdout, stderr


def kubectl(*args):
    return run(["kubectl", *args])[1]


def parse_netmap(payload):
    peers = {}
    self_entry = payload.get("Self") or {}
    for ip in self_entry.get("TailscaleIPs") or []:
        peers[ip] = {"host": self_entry.get("HostName", ""), "online": True, "self": True}
    for peer in (payload.get("Peer") or {}).values():
        for ip in peer.get("TailscaleIPs") or []:
            peers[ip] = {
                "host": peer.get("HostName", ""),
                "online": bool(peer.get("Online", False)),
                "last_seen": peer.get("LastSeen", ""),
            }
    return peers


def load_netmap():
    _, stdout, _ = run(["tailscale", "status", "--json"], check=False)
    try:
        payload = json.loads(stdout) if stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {}
    return parse_netmap(payload)


def collect_surface():
    routes = json.loads(
        kubectl("get", "httproutes.gateway.networking.k8s.io", "-A", "-o", "json")
    )
    services = json.loads(
        kubectl("get", "svc", "-n", "envoy-gateway-system", "-o", "json")
    )
    hostnames = set()
    for item in routes.get("items", []):
        for host in item.get("spec", {}).get("hostnames") or []:
            hostnames.add(host)
    lb_addresses = {}
    for item in services.get("items", []):
        ingress = (
            (item.get("status", {}).get("loadBalancer", {}) or {}).get("ingress")
            or []
        )
        for entry in ingress:
            if entry.get("ip"):
                lb_addresses[entry["ip"]] = item.get("metadata", {}).get("name", "")
    return sorted(hostnames), lb_addresses


def resolve(hostname):
    try:
        infos = socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError, OSError):
        return None, []
    ips = sorted({info[4][0] for info in infos})
    return (ips[0] if ips else None), ips


def probe_https(hostname):
    context = ssl._create_unverified_context()  # probe parity with curl -k; reachability only
    request = urllib.request.Request(f"https://{hostname}/", method="GET")
    try:
        with urllib.request.urlopen(
            request, timeout=PROBE_TIMEOUT, context=context
        ) as response:
            return response.status, ""
    except urllib.error.HTTPError as error:
        return error.code, ""
    except urllib.error.URLError as error:
        return 0, str(error.reason)
    except (ssl.SSLError, TimeoutError, OSError) as error:
        return 0, str(error)


def classify(hostname, code, detail, resolved_ip, all_ips, lb_addresses, peers):
    if code != 0:
        return "ok"
    if resolved_ip is None:
        return "no-dns"
    peer_ips = [ip for ip in all_ips if ip in peers]
    if peer_ips:
        peer = peers[peer_ips[0]]
        if not peer.get("online", True):
            return "peer-offline"
        return "timeout"
    if any(ip in lb_addresses for ip in all_ips):
        return "acl-blocked"
    if "Network is unreachable" in detail:
        return "peer-offline"
    return "timeout"


def probe_one(hostname, lb_addresses, peers):
    resolved_ip, all_ips = resolve(hostname)
    if resolved_ip is None:
        return {
            "hostname": hostname,
            "ip": "",
            "code": 0,
            "class": "no-dns",
            "detail": "hostname does not resolve",
        }
    code, detail = probe_https(hostname)
    cls = classify(hostname, code, detail, resolved_ip, all_ips, lb_addresses, peers)
    if cls == "acl-blocked":
        lb_ip = next((ip for ip in all_ips if ip in lb_addresses), resolved_ip)
        detail = f"LB {lb_ip} ({lb_addresses.get(lb_ip, '?')}) absent from prober netmap: {detail}"
    elif cls == "peer-offline":
        peer_ip = next((ip for ip in all_ips if ip in peers), resolved_ip)
        peer = peers.get(peer_ip, {})
        detail = f"peer {peer.get('host', '?')} last seen {peer.get('last_seen', '?')}: {detail}"
    if not detail:
        detail = cls
    return {
        "hostname": hostname,
        "ip": resolved_ip,
        "code": code,
        "class": cls,
        "detail": detail,
    }


def issue_exists(hostname):
    _, stdout, _ = run(
        [
            "gh",
            "issue",
            "list",
            "-R",
            FILING_REPO,
            "--state",
            "open",
            "--search",
            f"{hostname} in:title",
            "--json",
            "number",
            "--jq",
            "length",
        ],
        check=False,
    )
    text = stdout.strip()
    return bool(text) and text != "0"


def finding_body(result):
    lines = [
        f"Reachability finding: {result['hostname']} classified {result['class']}.",
        "",
        f"- Hostname: {result['hostname']}",
        f"- Resolved IP: {result['ip'] or 'unresolved'}",
        f"- HTTP code: {result['code']}",
        f"- Classification: {result['class']}",
        f"- Detail: {result['detail']}",
        f"- Detected: {datetime.datetime.now(datetime.UTC).isoformat(timespec='seconds')}",
        "",
        "Filed by the synthetic reachability surface (sks-audit-reachability).",
        "Only timeout on a netmap-present, online peer files as an outage.",
    ]
    return "\n".join(lines) + "\n"


def file_finding(result):
    body = finding_body(result)
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as handle:
        handle.write(body)
        body_path = handle.name
    try:
        run(
            [
                "gh",
                "issue",
                "create",
                "-R",
                FILING_REPO,
                "-t",
                f"Reachability: {result['hostname']} timeout",
                "--body-file",
                body_path,
            ]
        )
    finally:
        os.unlink(body_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--hostnames-json")
    parser.add_argument("--services-json")
    parser.add_argument("--netmap-json")
    args = parser.parse_args()
    if args.hostnames_json:
        with open(args.hostnames_json, encoding="utf-8") as fh:
            routes = json.loads(fh.read())
        hostnames = sorted(
            {
                host
                for item in routes.get("items", [])
                for host in item.get("spec", {}).get("hostnames") or []
            }
        )
    else:
        hostnames = None
    if args.services_json:
        with open(args.services_json, encoding="utf-8") as fh:
            services = json.loads(fh.read())
        lb_addresses = {}
        for item in services.get("items", []):
            ingress = (
                (item.get("status", {}).get("loadBalancer", {}) or {}).get("ingress")
                or []
            )
            for entry in ingress:
                if entry.get("ip"):
                    lb_addresses[entry["ip"]] = item.get(
                        "metadata", {}
                    ).get("name", "")
    else:
        lb_addresses = None
    if args.netmap_json:
        with open(args.netmap_json, encoding="utf-8") as fh:
            payload = json.loads(fh.read())
        peers = parse_netmap(payload)
    else:
        peers = None
    if hostnames is None or lb_addresses is None:
        live_hosts, live_lb = collect_surface()
        if hostnames is None:
            hostnames = live_hosts
        if lb_addresses is None:
            lb_addresses = live_lb
    if peers is None:
        peers = load_netmap()
    results = []
    for hostname in hostnames:
        results.append(probe_one(hostname, lb_addresses, peers))
    counts = {}
    for result in results:
        counts[result["class"]] = counts.get(result["class"], 0) + 1
    for result in results:
        print(
            f"{result['hostname']}\t{result['ip'] or '-'}\t"
            f"{result['code']}\t{result['class']}\t{result['detail']}"
        )
    self_ips = {ip for ip, peer in peers.items() if peer.get("self")}
    findings = [
        r for r in results if r["class"] == "timeout" and r["ip"] not in self_ips
    ]
    for result in results:
        if result["class"] == "timeout" and result["ip"] in self_ips:
            print(f"observation: self-probe timeout {result['hostname']} not filed")
    gaps = [r for r in results if r["class"] == "acl-blocked"]
    print(
        f"sweep: {len(results)} hostnames enumerated, "
        f"{counts.get('ok', 0)} ok, {len(findings)} timeout findings, "
        f"{len(gaps)} acl-blocked vantage gaps"
    )
    for result in findings:
        if issue_exists(result["hostname"]):
            print(f"known: {result['hostname']} already tracked")
        elif args.dry_run:
            print(f"dry-run: not filed {result['hostname']}")
        else:
            file_finding(result)
            print(f"filed: {result['hostname']}")
    if gaps:
        print(f"vantage gap: {len(gaps)} acl-blocked hosts reported, never filed")
    print(
        f"completion check: enumerated {len(results)} of {len(hostnames)} "
        f"hostnames, findings {len(findings)}, gaps {len(gaps)}"
    )


if __name__ == "__main__":
    main()
