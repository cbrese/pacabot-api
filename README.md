# Pacabot server API

Pacabot is the self-hosted trading bot for [Alpaca](https://alpaca.markets) accounts, with apps for iPhone, iPad
and Mac. The apps talk to a Pacabot server over the JSON API described here. Anyone can run a server that
answers it, on any platform, and point the apps at it.

- [openapi.yaml](openapi.yaml): the endpoints the apps use (OpenAPI 3.1), each marked `x-tier`: `required` for
  the apps to connect and show accounts, `control` to change settings from the app.
- [compatible-server.md](compatible-server.md): pairing and tokens, headers, freshness, and the order rules a
  server that trades must enforce.

## How it's kept true

The spec is checked every night against the reference server: every path must be a real route with the same
methods, and real answers (from a fake paper account) must validate against it. See [tests/](tests/).

## Versioning

`info.version` follows semver. A minor version adds endpoints or optional fields; a major version would change
or remove something the apps depend on. The apps decode leniently: a field a server leaves out gets a default.

## License

[Apache License 2.0](LICENSE).
