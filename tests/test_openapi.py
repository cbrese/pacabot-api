"""Checks openapi.yaml against the reference server (pacabot-core, installed alongside): every path is a route
there with the same methods, and real answers (from a fake paper account) validate against the spec: required
fields, types and nulls."""
import json
import os
import re
import shutil
from datetime import datetime, timezone

import pytest
import yaml
from openapi_schema_validator import OAS31Validator
from openapi_spec_validator import validate

from pacabot_core import pairing
from pacabot_core.paths import ACCOUNTS_DIR
from pacabot_core.web import app as web

SPEC_PATH = os.path.join(os.path.dirname(__file__), "..", "openapi.yaml")
GUIDE_PATH = os.path.join(os.path.dirname(__file__), "..", "compatible-server.md")
LOCAL = {"REMOTE_ADDR": "127.0.0.1"}
ACCOUNT = "t-spec"
SNAP = {"number": "PA000", "status": "ACTIVE", "equity": 100.0, "cash": 50.0, "invested": 50.0, "broker_equity": 98.0, "day_change": 1.0,
        "day_change_pct": 1.0, "market_open": False, "next_open": "2026-12-18T09:30:00-05:00",
        "next_close": "2026-12-18T16:00:00-05:00"}


@pytest.fixture(scope="module")
def spec():
    with open(SPEC_PATH) as f:
        return yaml.safe_load(f)


@pytest.fixture
def client(monkeypatch):
    """One paper account owned by the test user, with the broker faked out."""
    d = os.path.join(ACCOUNTS_DIR, ACCOUNT)
    os.makedirs(os.path.join(d, "logs"), exist_ok=True)
    with open(os.path.join(d, "account.env"), "w") as f:
        f.write("ALPACA_API_KEY=PKTEST\nALPACA_SECRET_KEY=x\nALPACA_PAPER=true\n")
    with open(os.path.join(d, "meta.json"), "w") as f:
        json.dump({"name": "Paper", "owner": "test@example.com", "viewers": []}, f)

    class Trading:
        def get_all_positions(self):
            return []

    monkeypatch.setattr(web, "account_snapshot", lambda acct: dict(SNAP))
    monkeypatch.setattr(web, "equity_history", lambda acct, rng: {
        "range": rng, "points": [{"ts": 1766000000, "equity": 99.0}, {"ts": 1766003600, "equity": 100.0}],
        "start": 99.0, "end": 100.0, "change": 1.0, "change_pct": 1.01, "mismatch": None})
    monkeypatch.setattr(web, "recent_orders", lambda acct: _orders())
    monkeypatch.setattr(web, "recent_plan", lambda acct: None)
    monkeypatch.setattr(web.Account, "trading_client", lambda self: Trading())
    web.app.config["TESTING"] = True
    yield web.app.test_client()
    shutil.rmtree(d, ignore_errors=True)


def _orders():
    """A plain limit order and an option spread (a multi-leg order), flattened into legs the way core lists them."""
    from types import SimpleNamespace

    from alpaca.trading.enums import OrderClass, OrderSide, OrderStatus

    from pacabot_core import options
    when = datetime(2026, 12, 18, 17, 13, tzinfo=timezone.utc)

    def order(id, symbol, side, **kw):
        base = dict(id=id, symbol=symbol, side=side, status=OrderStatus.NEW, notional=None, qty=1,
                    filled_avg_price=None, filled_at=None, submitted_at=when, created_at=when,
                    client_order_id=f"x-{id}", limit_price=None, order_class=OrderClass.SIMPLE, legs=None)
        return SimpleNamespace(**{**base, **kw})

    legs = [order("l1", "SHOP260108C00162500", OrderSide.BUY, qty=11),
            order("l2", "SHOP260108C00170000", OrderSide.SELL, qty=11)]
    spread = order("p1", None, None, qty=11, limit_price=4.45, legs=legs, order_class=OrderClass.MLEG,
                   client_order_id="spread-open-SHOP-20261218")
    return options.flatten([spread, order("s1", "AAPL", OrderSide.BUY, qty=3, limit_price=190.5)])


def test_the_spec_is_valid_openapi(spec):
    validate(spec)


def _routes():
    """Flask rules with their params as {} -> methods."""
    out = {}
    for rule in web.app.url_map.iter_rules():
        shape = re.sub(r"<(?:[^:>]+:)?[^>]+>", "{}", rule.rule)
        out.setdefault(shape, set()).update(rule.methods - {"HEAD", "OPTIONS"})
    return out


def test_every_spec_path_is_a_route_with_its_methods(spec):
    routes = _routes()
    missing = []
    for path, item in spec["paths"].items():
        shape = re.sub(r"\{[^}]+\}", "{}", path)
        for method in item:
            if method != "parameters" and method.upper() not in routes.get(shape, set()):
                missing.append(f"{method.upper()} {path}")
    assert not missing, missing


def test_every_operation_has_a_tier(spec):
    tiers = [op.get("x-tier") for item in spec["paths"].values() for m, op in item.items() if m != "parameters"]
    assert set(tiers) <= {"required", "control"}, tiers


def _errors(spec, path, method, value, status="200"):
    schema = spec["paths"][path][method]["responses"][status]
    if "$ref" in schema:
        schema = spec["components"]["responses"][schema["$ref"].rsplit("/", 1)[1]]
    schema = dict(schema["content"]["application/json"]["schema"], components=spec["components"])
    return [f"{list(e.absolute_path)}: {e.message[:200]}" for e in OAS31Validator(schema).iter_errors(value)]


@pytest.mark.parametrize("url,path", [
    ("/api/whoami", "/api/whoami"),
    ("/api/accounts", "/api/accounts"),
    ("/api/widget", "/api/widget"),
    ("/api/strategies", "/api/strategies"),
    (f"/api/a/{ACCOUNT}", "/api/a/{id}"),
    (f"/api/a/{ACCOUNT}/summary", "/api/a/{id}/summary"),
    (f"/api/a/{ACCOUNT}/orders", "/api/a/{id}/orders"),
    (f"/api/a/{ACCOUNT}/plan", "/api/a/{id}/plan"),
    (f"/api/a/{ACCOUNT}/details", "/api/a/{id}/details"),
    (f"/api/a/{ACCOUNT}/history?range=1D", "/api/a/{id}/history"),
])
def test_answers_match_the_spec(spec, client, url, path):
    resp = client.get(url, environ_base=LOCAL)
    assert resp.status_code == 200, resp.get_json()
    errors = _errors(spec, path, "get", resp.get_json())
    assert not errors, errors


def test_the_account_shows_up_with_a_snapshot(client):
    accounts = client.get("/api/accounts", environ_base=LOCAL).get_json()["accounts"]
    assert [a["id"] for a in accounts] == [ACCOUNT]
    assert accounts[0]["snapshot"]["equity"] == 100.0


def test_settings_answer_matches_the_spec(spec, client):
    resp = client.post(f"/api/a/{ACCOUNT}/settings", json={"values": {"TRADING_MODE": "paused"}},
                       headers={"X-Pacabot-Client": "1"}, environ_base=LOCAL)
    assert resp.status_code == 200, resp.get_json()
    assert not _errors(spec, "/api/a/{id}/settings", "post", resp.get_json())


def test_unknown_account_is_a_404_with_an_error(spec, client):
    resp = client.get("/api/a/nosuch/summary", environ_base=LOCAL)
    assert resp.status_code == 404
    assert not _errors(spec, "/api/a/{id}/summary", "get", resp.get_json(), "404")


def test_posts_need_the_client_header(client):
    resp = client.post(f"/api/a/{ACCOUNT}/notes", json={"text": "hi"}, environ_base=LOCAL)
    assert resp.status_code == 403


def test_the_documented_pairing_link_is_the_one_the_server_makes(spec):
    link = pairing.payload("CODE", ["https://a.example", "https://b.example"])
    assert link == "pacabot://pair?c=CODE&u=https%3A%2F%2Fa.example&u=https%3A%2F%2Fb.example"
    with open(GUIDE_PATH) as f:
        guide = f.read()
    claim = spec["paths"]["/api/pair/claim"]["post"]["description"]
    for text in (guide, claim):
        assert "pacabot://pair?c=<code>&u=" in text
