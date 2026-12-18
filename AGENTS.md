# pacabot-api

The public spec of the Pacabot server API: what a server must answer for the Pacabot apps to use it. Public and
Apache 2.0, so write nothing here about any one person's deployment (hosts, accounts, names) or private
extensions.

```
openapi.yaml           the spec (OpenAPI 3.1); every operation has x-tier: required or control
compatible-server.md   what the spec can't say: pairing, headers, freshness, order rules
tests/                 checks the spec against the reference server (pacabot-core, private for now, installed alongside)
```

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -e ../pacabot-core pytest pyyaml openapi-spec-validator
.venv/bin/python -m pytest -q tests      # spec is valid OpenAPI, paths are routes, real answers validate
```

## Rules

- **The spec follows the reference server.** When a core change alters an endpoint here (a field added, renamed,
  made nullable; a route changed), open a PR here too, and bump `info.version`: minor for additions, major for
  anything an existing server or app would break on.
- **Only what the apps need.** Add an endpoint only when the apps depend on it, with its tier. Extras stay out
  until they're stable.
- **Lenient by design.** The apps decode leniently: say which fields may be missing or null rather than
  requiring everything the reference server happens to send.
- These tests also run in core's CI on every core PR. A core change to an endpoint here comes with a PR here on a
  branch of the same name: each side's check uses the other's same-named branch when it exists, else main.
- Every change is a PR, squash merged.
