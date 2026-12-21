import subprocess

import pytest

SCRIPT = "security/sks-audit/scripts/sweep-auth-failures.py"

FLAG_HELP = (
    "Usage:",
    "  cloud-controller-manager [flags]",
    "Flags:",
    "--authorization-webhook-cache-unauthorized-ttl duration   The duration of "
    "unauthorized responses cached in memory. (default 10s)",
    "--webhook-tls-cert-file string               File containing the default "
    "x509 Certificate for HTTPS. (CA cert, if any, concatenated after server "
    "cert).",
    "  -h, --help                     help for cloud-controller-manager",
)
STARTUP_RACE = (
    "F1217 17:00:31.793297       1 main.go:60] Fatal error running "
    "cloud-controller-manager: unable to load configmap based "
    "request-header-client-ca-file: "
    '"https://127.0.0.1:6443/api/v1/namespaces/extension-apiserver-authentication/'
    'configmaps/extension-apiserver-authentication": dial tcp 127.0.0.1:6443: '
    "connect: connection refused"
)
NFD_UNAUTHORIZED = (
    'E1126 01:11:43.793297  nfd-worker.go:261] "failed to get self pod, cannot '
    'inherit ownerReference for NodeFeature" err="Unauthorized"'
)


@pytest.mark.parametrize(
    "line",
    [
        NFD_UNAUTHORIZED,
        "Get "
        '"https://10.43.0.1:443/api/v1/namespaces/x/pods": '
        "x509: certificate signed by unknown authority",
        "tls: failed to verify certificate: "
        "x509: certificate has expired or is not yet valid",
        '{"errors":[{"code":"UNAUTHORIZED","message":"unauthorized to access repository"}]}',
        "unauthorized: authentication required",
        "NOAUTH Authentication required.",
        "Error response from daemon: no basic auth credentials",
    ],
)
def test_error_forms_mark(load_script, line):
    assert load_script(SCRIPT).MARKER_PATTERN.search(line)


@pytest.mark.parametrize("line", FLAG_HELP)
def test_flag_help_does_not_mark(load_script, line):
    assert not load_script(SCRIPT).MARKER_PATTERN.search(line)


def test_startup_race_with_flag_help_yields_no_marker(gh, load_script):
    sweep = load_script(SCRIPT)
    gh.results = [
        subprocess.CompletedProcess(
            [],
            0,
            stdout=("\n".join([*FLAG_HELP, STARTUP_RACE]) + "\n").encode(),
            stderr=b"",
        )
    ]
    assert (
        sweep.previous_log_marker(
            "kube-system", "cloud-controller-manager-manash", "cloud-controller-manager"
        )
        is None
    )


def test_precedent_line_is_returned_as_the_marker(gh, load_script):
    sweep = load_script(SCRIPT)
    gh.results = [
        subprocess.CompletedProcess(
            [],
            0,
            stdout=(
                "\n".join(
                    [
                        "I1126 01:11:43.000000       1 nfd-worker.go:85] starting",
                        NFD_UNAUTHORIZED,
                    ]
                )
                + "\n"
            ).encode(),
            stderr=b"",
        )
    ]
    assert (
        sweep.previous_log_marker(
            "node-feature-discovery-system",
            "node-feature-discovery-worker-97d29",
            "worker",
        )
        == NFD_UNAUTHORIZED
    )
