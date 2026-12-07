#!/usr/bin/env python3

import argparse
import json
import subprocess
import sys
from urllib.parse import parse_qs, urlparse

MODEL_PARAM_KEYS = ("model",)
HEADLESS_SUFFIX = "-headless"


def run(command):
    result = subprocess.run(command, capture_output=True, check=False)
    stdout = result.stdout.decode("utf-8", errors="replace")
    stderr = result.stderr.decode("utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"{command[0]} failed: {stderr.strip()}")
    return stdout


def kubectl_json(*args):
    return json.loads(run(["kubectl", *args, "-A", "-o", "json"]))


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def collect_live():
    try:
        scrapes = kubectl_json("get", "vmservicescrape")
        routes = kubectl_json("get", "aigatewayroute")
        aiservices = kubectl_json("get", "aiservicebackend")
        backends = kubectl_json("get", "backend.gateway.envoyproxy.io")
        services = kubectl_json("get", "svc")
    except RuntimeError as exc:
        raise RuntimeError(
            f"{exc} — the agent identity is Forbidden on these CR kinds on "
            "nishir; dump them from the CP-admin vantage (ssh root@ashira, "
            "KUBECONFIG=/etc/rancher/rke2/rke2.yaml) and pass the files via "
            "the --*-json flags"
        ) from exc
    return scrapes, routes, aiservices, backends, services


def normalize_service(name):
    if name.endswith(HEADLESS_SUFFIX):
        return name[: -len(HEADLESS_SUFFIX)]
    return name


def selector_matches(selector, labels):
    labels = labels or {}
    for key, value in (selector.get("matchLabels") or {}).items():
        if labels.get(key) != value:
            return False
    for expr in selector.get("matchExpressions") or []:
        key = expr.get("key", "")
        op = expr.get("operator", "")
        values = set(expr.get("values") or [])
        present = key in labels
        if op == "In" and labels.get(key) not in values:
            return False
        if op == "NotIn" and labels.get(key) in values:
            return False
        if op == "Exists" and not present:
            return False
        if op == "DoesNotExist" and present:
            return False
    return True


def scrape_model_params(scrape):
    params = []
    for endpoint in scrape.get("spec", {}).get("endpoints", []) or []:
        for key, values in (endpoint.get("params") or {}).items():
            if any(marker in key.lower() for marker in MODEL_PARAM_KEYS):
                for value in values or []:
                    params.append(f"params.{key}={value}")
        path = endpoint.get("path") or ""
        query = urlparse(path).query
        for key, values in parse_qs(query).items():
            if any(marker in key.lower() for marker in MODEL_PARAM_KEYS):
                for value in values:
                    params.append(f"path.{key}={value}")
    return params


def service_value(param):
    return param.split("=", 1)[1]


def backend_service(backend):
    spec = backend.get("spec", {})
    for ep in spec.get("endpoints", []) or []:
        host = (ep.get("fqdn") or {}).get("hostname", "")
        parts = host.split(".")
        if len(parts) == 5 and parts[2:] == ["svc", "cluster", "local"]:
            return parts[1], normalize_service(parts[0])
    return None


def route_service_index(routes, aiservices, backends, services):
    # (ns, name) -> resolved in-cluster service (ns, normalized name) or None
    resolved = {}
    for backend in backends.get("items", []):
        meta = backend.get("metadata", {})
        resolved[(meta.get("namespace", ""), meta.get("name", ""))] = (
            backend_service(backend)
        )
    aiservice_target = {}
    for aiservice in aiservices.get("items", []):
        meta = aiservice.get("metadata", {})
        ref = aiservice.get("spec", {}).get("backendRef", {}) or {}
        key = (meta.get("namespace", ""), ref.get("name", ""))
        aiservice_target[(meta.get("namespace", ""), meta.get("name", ""))] = (
            resolved.get(key)
        )
    svc_keys = {
        (m.get("namespace", ""), normalize_service(m.get("name", "")))
        for m in services.get("items", [])
    }
    index = {}  # (svc_ns, svc_name) -> list of (route_ns, route_name, models)
    for route in routes.get("items", []):
        meta = route.get("metadata", {})
        ns = meta.get("namespace", "")
        route_key = (ns, meta.get("name", ""))
        for rule in route.get("spec", {}).get("rules", []) or []:
            for ref in rule.get("backendRefs", []) or []:
                kind = ref.get("kind", "")
                name = ref.get("name", "")
                model = ref.get("modelNameOverride")
                if model:
                    model = model.lstrip("~")
                target = None
                if kind in ("", "Service"):
                    # AI Gateway names its AIServiceBackends after the
                    # provider and omits kind; try that first, then Service.
                    target = aiservice_target.get((ns, name))
                    if target is None:
                        candidate = (ns, normalize_service(name))
                        if candidate in svc_keys:
                            target = candidate
                else:
                    target = aiservice_target.get((ns, name))
                if target is None:
                    continue
                entry = index.setdefault(target, {})
                models = entry.setdefault(route_key, set())
                if model:
                    models.add(model)
    return index


def evaluate(scrapes, routes, aiservices, backends, services):
    index = route_service_index(routes, aiservices, backends, services)
    svc_by_selector = {}
    for svc in services.get("items", []):
        meta = svc.get("metadata", {})
        key = (meta.get("namespace", ""), meta.get("name", ""))
        svc_by_selector[key] = svc.get("spec", {}).get("selector") or {}

    findings = []
    lines = []
    items = scrapes.get("items", [])
    for scrape in items:
        meta = scrape.get("metadata", {})
        ns = meta.get("namespace", "")
        name = meta.get("name", "")
        identity = f"{ns}/{name}"
        model_params = scrape_model_params(scrape)
        if not model_params:
            continue
        selector = scrape.get("spec", {}).get("selector", {}) or {}
        matched = sorted(
            svc_name
            for (svc_ns, svc_name), labels in svc_by_selector.items()
            if svc_ns == ns and selector_matches(selector, labels)
        )
        fronting = {}
        for svc_name in matched:
            for route_key, models in index.get((ns, svc_name), {}).items():
                fronting.setdefault(route_key, set()).update(models)
        declared = set()
        for models in fronting.values():
            declared.update(models)
        record = {
            "identity": identity,
            "model_params": model_params,
            "services": matched,
            "routes": sorted(
                f"{route_ns}/{route_name}" for route_ns, route_name in fronting
            ),
            "declared_models": sorted(declared),
            "reasons": [],
            "details": [],
        }
        if not fronting:
            record["reasons"].append("contract-param-no-route")
            record["details"].append(
                f"model params {model_params} but no AIGatewayRoute fronts "
                f"services {matched or '(none selected)'}"
            )
        else:
            for param in model_params:
                value = service_value(param)
                if value not in declared:
                    record["reasons"].append("contract-mismatch")
                    record["details"].append(
                        f"{param} matches no modelNameOverride "
                        f"{sorted(declared)} declared by routes "
                        f"{record['routes']}"
                    )
        if record["reasons"]:
            findings.append(record)
        else:
            lines.append(
                f"ok: scrape {identity} {model_params} matches declared "
                f"{sorted(declared)} via routes {record['routes']}"
            )
    return items, findings, lines


def main():
    parser = argparse.ArgumentParser(
        description="Audit VMServiceScrape model params against AIGatewayRoute "
        "modelNameOverride declarations."
    )
    parser.add_argument("--scrapes-json")
    parser.add_argument("--routes-json")
    parser.add_argument("--aiservices-json")
    parser.add_argument("--backends-json")
    parser.add_argument("--services-json")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print findings but exit 0 (read-only rehearsal)",
    )
    args = parser.parse_args()
    offline = args.scrapes_json is not None
    if offline:
        missing = [
            flag
            for flag, value in (
                ("--routes-json", args.routes_json),
                ("--aiservices-json", args.aiservices_json),
                ("--backends-json", args.backends_json),
                ("--services-json", args.services_json),
            )
            if value is None
        ]
        if missing:
            parser.error(f"--scrapes-json requires {', '.join(missing)}")
        scrapes = load_json(args.scrapes_json)
        routes = load_json(args.routes_json)
        aiservices = load_json(args.aiservices_json)
        backends = load_json(args.backends_json)
        services = load_json(args.services_json)
    else:
        scrapes, routes, aiservices, backends, services = collect_live()

    items, findings, lines = evaluate(
        scrapes, routes, aiservices, backends, services
    )
    model_scrapes = sum(1 for _ in lines) + len(findings)
    for line in lines:
        print(line)
    findings.sort(key=lambda record: record["identity"])
    for record in findings:
        print(
            f"finding: scrape model drift {record['identity']}"
            f" reasons: {', '.join(sorted(set(record['reasons'])))}"
        )
        for detail in record["details"]:
            print(f"  {detail}")
    print(
        f"sweep: {len(items)} vmservicescrapes enumerated,"
        f" {model_scrapes} carry model params, {len(findings)} flagged"
    )
    print(
        f"completion check: enumerated {len(items)} of {len(items)}"
        f" vmservicescrapes, findings {len(findings)}"
    )
    if findings and not args.dry_run:
        sys.exit(1)


if __name__ == "__main__":
    main()
