#!/usr/bin/env python3
"""Live fixture eval for the TLS expiry sweep.

Stage 0 checks the window primitives offline. Stages 1-4 seed a
short-duration self-signed Certificate in kube-system through the
CP-admin vantage (ssh root@ashira), prove the census flags it, then
delete it and prove the finding clears. Scratch state and the seeded
objects clean up on exit. `--primitives-only` stops after stage 0.
"""

import datetime
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[3]
        / "software-development/sks-review/scripts"
    ),
)
from eval_harness import fail, load_sweep, passed, stage

SWEEP = Path(__file__).resolve().parent.parent / "scripts" / "sweep-tls-expiry.py"
PY = "python3"
SSH = os.environ.get("EVAL_SSH_TARGET", "root@ashira")
KCTL = "/var/lib/rancher/rke2/bin/kubectl"
NAMESPACE = "kube-system"
CERT = f"pz-probe-tls-{int(time.time())}"
SECRET = f"{CERT}-tls"
SSH_OPTS = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", SSH]
REMOTE_PREFIX = f"KUBECONFIG=/etc/rancher/rke2/rke2.yaml {KCTL}"


def ssh_run(remote_cmd, capture=True):
    return subprocess.run(
        [*SSH_OPTS, remote_cmd],
        capture_output=capture,
        text=True,
        check=False,
        timeout=120,
    )


def remote_kubectl(*args):
    joined = " ".join(shlex.quote(a) for a in args)
    return ssh_run(f"{REMOTE_PREFIX} {joined}")


def remote_kubectl_quiet(*args):
    joined = " ".join(shlex.quote(a) for a in args)
    return ssh_run(f"{REMOTE_PREFIX} {joined}", capture=False)


def make_cert(m_now, name, out_days, renew_before=None, ready="True"):
    return {
        "metadata": {"namespace": "eval", "name": name},
        "spec": {
            "secretName": f"{name}-tls",
            "renewBefore": renew_before,
            "dnsNames": [],
        },
        "status": {
            "notAfter": (
                m_now + datetime.timedelta(days=out_days)
            ).isoformat().replace("+00:00", "Z"),
            "conditions": [
                {"type": "Ready", "status": ready, "reason": "Ready"}
            ],
        },
    }


def stage_primitives():
    stage(0, "window primitives assert directly")
    m = load_sweep(SWEEP)
    now = datetime.datetime.now(datetime.UTC)

    vpa = m.evaluate_certificate(
        make_cert(now, "vpa", 2, renew_before="24h"), now
    )
    assert "expiry-window" in vpa["reasons"], vpa
    print(
        f"vpa shape 2d out 24h renewBefore: window "
        f"{m.fmt_delta(m.expiry_window(make_cert(now, 'v', 2, renew_before='24h')))} "
        f"-> {vpa['reasons']}"
    )
    vpa_fresh = m.evaluate_certificate(
        make_cert(now, "vpa", 40, renew_before="24h"), now
    )
    assert vpa_fresh["reasons"] == [], vpa_fresh
    print("vpa shape 40d out: quiet (window is 30d floor, not 3d)")
    acme = m.evaluate_certificate(make_cert(now, "acme", 20), now)
    assert "expiry-window" in acme["reasons"], acme
    print("acme shape 20d out no renewBefore: 30d bar -> flagged")
    acme_far = m.evaluate_certificate(make_cert(now, "acme", 40), now)
    assert acme_far["reasons"] == [], acme_far
    print("acme shape 40d out: quiet")
    not_ready = m.evaluate_certificate(
        make_cert(now, "broken", 90, ready="False"), now
    )
    assert "not-ready" in not_ready["reasons"], not_ready
    print("ready=False shape: flagged regardless of window")
    cross = m.served_findings(
        "flux.i.shikanime.studio",
        {"hostname": "flux.i.shikanime.studio",
         "not_after": "2027-01-01T00:00:00+00:00"},
        [make_cert(now, "flux", 90)],
    )
    assert cross and cross[0]["reasons"] == ["served-mismatch"], cross
    print("served-vs-CR mismatch shape: flagged")
    assert m.in_scope("flux.i.shikanime.studio")
    assert not m.in_scope("flux" + m.OUT_OF_SCOPE_SUFFIXES[0])
    print("ts.net out of scope: ok")
    print("primitives: window formula, ready flag, served diff, scope ok")


def cleanup_seeded():
    remote_kubectl_quiet(
        "delete", "certificate", CERT, "-n", NAMESPACE, "--ignore-not-found"
    )
    remote_kubectl_quiet(
        "delete", "secret", SECRET, "-n", NAMESPACE, "--ignore-not-found"
    )


def fetch_certs(out_path):
    result = ssh_run(
        f"{REMOTE_PREFIX} get certificates.cert-manager.io -A -o json"
    )
    out_path.write_text(result.stdout)


def census(state_path, dump_path):
    result = subprocess.run(
        [PY, str(SWEEP), "--state", str(state_path), "--dry-run",
         "--skip-probes", "--certificates-json", str(dump_path)],
        capture_output=True, text=True, check=False, timeout=300,
    )
    return result.stdout + result.stderr


def main() -> int:
    stage_primitives()
    if "--primitives-only" in sys.argv:
        passed("primitives verified (live stages skipped)")
        return 0

    work = Path(tempfile.mkdtemp(prefix="tls-eval."))
    state_path = work / "state.json"
    dump_path = work / "certs.json"
    dump_after = work / "certs-after.json"
    cert_yaml = work / "cert.yaml"
    try:
        stage(1, "seed solver-less self-signed Certificate")
        cert_yaml.write_text(
            f"""apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: {CERT}
  namespace: {NAMESPACE}
spec:
  secretName: {SECRET}
  duration: 48h
  renewBefore: 6h
  dnsNames:
    - {CERT}.{NAMESPACE}.svc.cluster.local
  issuerRef:
    name: nishir-selfsigned
    kind: ClusterIssuer
"""
        )
        subprocess.run(
            ["scp", "-o", "BatchMode=yes", str(cert_yaml),
             f"{SSH}:/tmp/tls-probe-cert.yaml"],
            check=False, timeout=120,
        )
        ssh_run(f"{REMOTE_PREFIX} apply -f /tmp/tls-probe-cert.yaml", capture=False)
        shown = remote_kubectl(
            "get", "certificate", CERT, "-n", NAMESPACE,
            "-o", "custom-columns=NAME:.metadata.name,DUR:.spec.duration",
            "--no-headers",
        )
        print(shown.stdout, end="")

        stage(2, "wait for Ready")
        ready = ""
        for _ in range(30):
            result = remote_kubectl(
                "get", "certificate", CERT, "-n", NAMESPACE, "-o",
                "jsonpath={.status.conditions[0].status} {.status.notAfter}",
            )
            ready = result.stdout.strip()
            if ready.startswith("True"):
                break
            time.sleep(2)
        print(f"seeded cert: {ready}")
        if not ready.startswith("True"):
            fail("seeded cert never Ready")

        stage(3, "census flags the seeded cert")
        found = ""
        for _ in range(15):
            fetch_certs(dump_path)
            found = census(state_path, dump_path)
            if f"finding: tls expiry {NAMESPACE}/{CERT}" in found:
                break
            time.sleep(2)
        print(found, end="")
        if f"finding: tls expiry {NAMESPACE}/{CERT} reasons:" not in found \
                or "expiry-window" not in found:
            fail("seeded cert not flagged expiry-window")
        if "certificates enumerated" not in found:
            fail("census completion line missing")

        stage(4, "delete seeded cert, finding clears")
        cleanup_seeded()
        gone = ""
        for _ in range(15):
            result = remote_kubectl(
                "get", "certificate", CERT, "-n", NAMESPACE
            )
            gone = result.stdout + result.stderr
            if "not found" in gone.lower():
                break
            time.sleep(2)
        if "not found" not in gone.lower():
            fail("seeded cert not deleted")
        print(f"seeded cert deleted: {CERT}")
        fetch_certs(dump_after)
        cleared = census(state_path, dump_after)
        if f"finding: tls expiry {NAMESPACE}/{CERT}" in cleared:
            fail("seeded cert still flagged after deletion")
        print("clear shape: census without the seeded cert flags nothing for it")
    finally:
        cleanup_seeded()
        shutil.rmtree(work, ignore_errors=True)
    passed(f"{CERT} flagged expiry-window, clears after deletion")
    return 0


if __name__ == "__main__":
    sys.exit(main())
