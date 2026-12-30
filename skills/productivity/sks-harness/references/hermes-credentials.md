# Hermes profile credentials

Read this file when an MCP server or peer fails with an unresolved variable or
a 401 in one Hermes profile, after a profile is created, or after a token is
rotated.

Hermes resolves `${env:NAME}` in its config only from the `.env` of the profile
that runs. A variable of the process or the container does not count, so a new
or freshly restored profile has no credentials until its own `.env` names them.

1. Check. This prints names only, never values, and writes nothing:

   ```bash
   python3 scripts/profile_env.py
   ```

   It reads which names the shared config and each profile's config use, and
   compares each `.env` with the source. The source is the environment of the
   shell, then the `.env` of the default profile. Exit 1 means that a value is
   missing or differs.

2. Show the user the list of profiles and names, and ask before writing, unless
   they already asked for the repair.

3. Write, then run the check again:

   ```bash
   python3 scripts/profile_env.py --apply
   python3 scripts/profile_env.py
   ```

   Other keys in each `.env` stay as they are.

4. Reload the gateway in the way the host does it, and ask first: a restart
   stops the cards in progress. Then call one tool of the server that failed.

- Run it where the current token is in the environment. After a rotation, a
  shell that started earlier still holds the old token and would write it back.
- `no value found for NAME` means that neither source has it. Get it from the
  secret store of the host; never ask for it in chat.
- Never read, print or paste a `.env` to find the problem. The check is enough.
