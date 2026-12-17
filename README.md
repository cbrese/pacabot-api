# Pacabot server API

Pacabot is an independent, self-hosted trading bot, with apps for iPhone, iPad and Mac (in beta through
TestFlight). Its server isn't public yet. It works with accounts at Alpaca, mostly paper (simulated) ones, using
each person's own API keys. The apps talk to a Pacabot server over the JSON API described here, so others can
build servers that work with them.

## Not affiliated with Alpaca

Pacabot is an independent project. It isn't made, endorsed or supported by Alpaca, and isn't affiliated with
AlpacaDB, Inc., Alpaca Securities LLC or Alpaca Crypto LLC. "Alpaca" is a trademark of AlpacaDB, Inc., used here
only to say which broker Pacabot works with.

Pacabot isn't a broker or financial adviser and holds no one's money: each person uses their own brokerage
account and API keys. Nothing here is investment advice. Automated trading can lose money; paper (simulated)
accounts are the default.

## What's here

- [openapi.yaml](openapi.yaml): the endpoints the apps use (OpenAPI 3.1), each marked `x-tier`: `required` for
  the apps to connect and show accounts, `control` to change settings from the app.
- [compatible-server.md](compatible-server.md): pairing and tokens, headers, freshness, and the order rules a
  server that trades must enforce.

## How it's kept true

The spec is checked against Pacabot's own server (not public yet) on every change here and once a day: every
path must be a route there with the same methods, and its answers for a test paper account, with the broker
faked out, must validate against the spec. [tests/](tests/) shows what is covered; the tests need that server's
code, so they can't be run from this repo alone yet.

## Versioning

`info.version` follows semver. A minor version adds endpoints or optional fields; a major version would change
or remove something the apps depend on. The apps decode leniently: a field a server leaves out gets a default.

## License

[Apache License 2.0](LICENSE).
