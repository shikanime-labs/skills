# Fleet Runtime

Runtime traps for audit sweeps on this fleet. Load when a sweep
script or read misbehaves (proxy pins, dead vantages, DNS).

- Never pin a proxy into a script or cron without a liveness check: the
  legacy `HTTP(S)_PROXY=http://127.0.0.1:8899` DoH/pin bridge is retired
  — strip `:8899` pins on sight and run bare (a `NO_PROXY` var alone is
  harmless). With any proxy env set, kubectl against `*.ts.net` dies
  with a misleading `no A record for …ts.net` unless
  `NO_PROXY="127.0.0.1,localhost,.ts.net,100.64.0.0/10"`. If egress or
  DNS actually dies, diagnose the resolver leg node-side (tailscale DNS,
  netcheck) — do not resurrect scratch proxies.

- Alertmanager and vmselect reads through the kubectl svc-proxy are dead
  on this fleet (`services/proxy` Forbidden, `:8481` proxy BadRequest for
  the automata SA — a per-identity verdict; a `BadRequest` is a suspect
  expression until `up` answers on that route);
  org-level `/orgs/<org>/<type>/alerts` endpoints 404 with the current
  token — sweep per repo instead. Working vantages and fallbacks:
  `references/monitoring-reads.md`.
