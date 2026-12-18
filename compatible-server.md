# Writing a Pacabot-compatible server

The Pacabot apps work with any server that answers the API in [openapi.yaml](openapi.yaml) the same way. This
page covers what the spec can't say: sign-in, headers, freshness, and the rules a server must hold to before it
places any order.

## What the apps need

| Tier | Endpoints | Without them |
|---|---|---|
| required | `POST /api/pair/claim`, `GET /api/whoami`, `/api/accounts`, `/api/widget`, `/api/a/{id}` or its parts (`summary`, `orders`, `plan`, `details`), `/api/a/{id}/history` | The app can't connect or show accounts |
| control | `POST /api/a/{id}/settings`, `/api/a/{id}/notes`, `/api/a/{id}/name`, `GET /api/strategies` | Read only: the owner can't change anything |

The apps also ask for a few extras that aren't specified yet (market comparison lines, trade and symbol details,
approvals). Answer those with 404 and the apps hide the feature.

The parts (`/summary`, `/orders`, `/plan`, `/details`) load an account progressively. A server may answer only
`GET /api/a/{id}` with everything; the app falls back to it when a part answers 404.

Anything else Pacabot's own server answers is not part of this spec and may change without notice.

## Signing in

1. A signed-in person asks the server for a pairing code. The server shows
   `pacabot://pair?c=<code>&u=<https base url>` as a QR code or link (repeat `u=` for more than one address).
   Codes are single use and short lived (minutes).
2. The app posts `{"code", "name"}` to `/api/pair/claim` at each address until one answers, and keeps the
   returned `token` in the device's Keychain.
3. Every later request sends `Authorization: Bearer <token>`. Tokens are per device, so one can be revoked
   alone. Store only a hash of each token.

How the first person signs in (and gets that first code) is up to the server.

## Headers

- Every POST to `/api/...` must send `Content-Type: application/json` and `X-Pacabot-Client: 1`. Refuse
  anything else with 403: it's what stops a web page from posting on a signed-in browser's behalf.
- GET answers should carry an `ETag` and `Cache-Control: no-cache`, and answer `If-None-Match` with 304 when
  nothing changed. Honour `Accept-Encoding: gzip`.

## Freshness

Each account part carries `as_of` and (except details) `rev`: a short token of the account's state, derived from
something that changes with any fill, deposit or fee but not with price ticks (cash works). The app shows a part
as fresh only when its `rev` matches the summary's; otherwise it shows the last copy as updating and asks again
in a few seconds. The plan is never computed while the app waits: return the last one, with `"refreshing": true`
while a newer one is being made. The value chart's last point should equal the summary's equity.

## Accounts and roles

Each account has one owner and any number of viewers. `/api/accounts` lists only accounts the caller owns or
views; any other account id answers 404 (never 403), so its existence isn't revealed. Changes (settings,
name) are for the owner only.

## Order rules

The apps can change settings, pause and resume trading, and switch strategies, so a server that trades must
hold every order to these rules at the moment it submits it, whatever asked for it:

1. **Trading mode.** `paused` places nothing; `exits_only` places no buys.
2. **Paper first.** Orders on live (real-money) accounts are refused unless the server and the account are both
   explicitly set up for live trading, with the live account number confirmed in the account's own config.
3. **Size.** Buys are dollar amounts no bigger than the account's maximum order size.
4. **Budget.** Buys fit the account's budget less its cash reserve, and never exceed real cash. Margin, if
   offered at all, is for paper accounts only and opt in.
5. **Daily spend.** Buys today, counted from the broker's own order list so a restart can't reset it, plus this
   one stay within the daily limit.
6. **No shorting.** Sells never exceed what's held, with three covered exceptions for options. An option spread:
   a contract sold only in the same order as one bought of the same underlier, expiry and kind, so the most it
   can lose is what it cost (that counts against the budget and daily spend). A covered call: a call sold
   against 100 shares held per contract, which can't then be sold until the call is bought back. A cash-secured
   put: a put sold with its strike x 100 per contract kept in cash (out of the cash budget) until it's bought
   back. No order may leave a sold contract uncovered, counting orders not filled yet and contracts or shares
   that open orders are already selling.
7. **Idempotency.** Every order has a deterministic client order id (e.g. `entry-AMZN-20261211-t2`) that has
   never been used at the broker, so a retry after a crash finds the earlier order instead of placing another.
8. **One engine per account.** Two engines must never trade the same account at once (a lease or lock).

A simple way to hold to these is a single function as the only path to the broker's order endpoint, with these
checks inside it.

These rules limit mistakes; they don't make trading safe or profitable. Whoever runs a server is responsible for
the orders it places. The spec is provided as is (see [LICENSE](LICENSE)).
