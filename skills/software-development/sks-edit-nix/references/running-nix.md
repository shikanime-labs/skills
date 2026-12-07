# Running Nix on This Host

Host execution routes for `nix` commands. Load when `nix` is
missing from a tool PATH or `nix eval` reports disk-full on a
cache.

- The execute_code kernel does not carry `nix` on its PATH. Route `nix fmt`,
  `nix flake lock`, and `nix eval` probes through the terminal tool with
  the checkout as workdir; keep the file edits themselves in
  patch/execute_code.
- When `nix eval` dies with `database or disk is full` on a sqlite/packfile
  under `~/.cache/nix/`, purge the fetch caches
  (`rm -rf ~/.cache/nix/tarball-cache-v2`) and retry before investigating
  the filesystem: the fetcher cache's git-pack writes hit ENOSPC
  transiently, so `df` shows free space again by the time you look, and
  the cache is pure cache — nix refetches everything it needs.
