"""
Does every parameter do what it says — on every Python entry point?

The cases and their independent expectations live in tests/spec/param_cases.py; the Java and JMeter
ports run the same ones through tests/spec/port_check.py --params.
"""
import importlib.util
import json
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

import pytest
from click.testing import CliRunner

from mockjutsu.cli import main as cli
from mockjutsu.core import ALL_TYPES, jutsu
from mockjutsu.errors import MockJutsuError
from mockjutsu.masker import _MASKERS, _keep, apply_mask
from mockjutsu.params import PARAM_SCHEMA
from mockjutsu.regulations import REGULATION_TAGS
from spec.param_cases import CASES, FEDEX_SAMPLES, INVALID, UPS_SAMPLES, fedex, ups

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _docker_app():
    """What the Docker image serves (granian api.main:app); must be the packaged app itself."""
    spec = importlib.util.spec_from_file_location("docker_api_main", ROOT / "api" / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


from mockjutsu.api.main import app as start_api_app  # noqa: E402

APPS = {"start-api": TestClient(start_api_app), "docker": TestClient(_docker_app())}


def test_docker_image_serves_the_packaged_app():
    assert _docker_app() is start_api_app


def _id(c):
    return f"{c['t']}-{c['loc']}-" + ",".join(f"{k}={v}" for k, v in c["kw"].items())


def _wrong(c, values):
    values = [v if isinstance(v, str) else str(v) for v in values]
    assert values
    return [v[:120] for v in values if not c["check"](v)][:3]


def test_carrier_oracles_accept_published_numbers():
    assert all(map(ups, UPS_SAMPLES)) and all(map(fedex, FEDEX_SAMPLES))
    assert not ups("1Z5R89390357567128") and not fedex("986578788856")


def test_every_parameter_has_a_case():
    used = {(c["t"], p) for c in CASES for p in c["kw"]}
    names_ru_only = {("firstname", "gender"), ("cardowner", "gender")}  # checked below
    missing = {(t, p) for p, types in PARAM_SCHEMA.items() for t in types} - used - names_ru_only
    # secret / nnz / dims / payload only make sense together with their partner
    assert not missing, f"parameters without a case: {sorted(missing)}"


@pytest.mark.parametrize("locale", ["TR", "US", "UK", "DE", "FR", "RU"])
def test_gender_selects_the_name_pool(locale):
    from mockjutsu.generators.name_data import NAME_POOLS
    for gender in ("female", "male"):
        pool = set(NAME_POOLS[locale][gender])
        assert {jutsu.generate("firstname", locale=locale, gender=gender) for _ in range(60)} <= pool


@pytest.mark.parametrize("c", CASES, ids=_id)
def test_core(c):
    assert not _wrong(c, [jutsu.generate(c["t"], locale=c["loc"], **c["kw"]) for _ in range(40)])


@pytest.mark.parametrize("c", CASES, ids=_id)
def test_cli(c):
    args = ["--locale", c["loc"]]
    for k, v in c["kw"].items():
        if v is not False:
            args += [f"--{k}"] if v is True else [f"--{k}", str(v)]
    one = CliRunner().invoke(cli, ["generate", c["t"], *args])
    many = CliRunner().invoke(cli, ["bulk", c["t"], "--count", "10", *args])
    assert one.exit_code == 0 and many.exit_code == 0, one.output + many.output
    assert not _wrong(c, [one.output.rstrip("\n"), *json.loads(many.output)])


@pytest.mark.parametrize("app", APPS)
@pytest.mark.parametrize("c", CASES, ids=_id)
def test_rest(app, c):
    params = {**c["kw"], "locale": c["loc"]}
    one = APPS[app].get(f"/generate/{c['t']}", params=params)
    many = APPS[app].get(f"/bulk/{c['t']}", params={**params, "count": 10})
    assert one.status_code == many.status_code == 200, one.text + many.text
    assert not _wrong(c, [one.json()["result"], *many.json()["results"]])


# ── wrong input is refused everywhere ────────────────────────────────────────

@pytest.mark.parametrize("t,param,value,_q", INVALID, ids=lambda x: str(x))
def test_invalid_value_is_refused(t, param, value, _q):
    with pytest.raises(MockJutsuError):
        jutsu.generate(t, **{param: value})
    assert CliRunner().invoke(cli, ["generate", t, f"--{param}", str(value)]).exit_code != 0
    for client in APPS.values():
        for path in ("generate", "bulk"):
            assert client.get(f"/{path}/{t}", params={param: value}).status_code == 422


def test_no_type_swallows_a_foreign_parameter():
    sample = {"network": "amex", "min": 5, "max": 9, "gender": "f", "currency": "btc", "words": 12, "carrier": "ups",
              "amount": 5, "pair": "EUR/USD", "description": True, "secret": "a", "payload": "b", "algorithm": "md5",
              "format": "rgb", "start": "2020-01-01", "end": "2021-01-01", "strict": True, "pattern": "a", "dims": 4,
              "nnz": 2, "netwrok": "amex"}
    assert set(PARAM_SCHEMA) < set(sample)
    for t in ALL_TYPES:
        for name, value in sample.items():
            if t not in PARAM_SCHEMA.get(name, ()):
                with pytest.raises(MockJutsuError):
                    jutsu.generate(t, **{name: value})


@pytest.mark.parametrize("app", APPS)
@pytest.mark.parametrize("path", ["/generate/cardnum", "/bulk/cardnum"])
def test_rest_refuses_unknown_query_parameter(app, path):
    r = APPS[app].get(path, params={"netwrok": "amex"})
    assert r.status_code == 422 and "netwrok" in r.json()["error"]


# ── masking never returns the original ───────────────────────────────────────

IBAN = "DE89370400440532013000"


@pytest.mark.parametrize("app", APPS)
def test_rest_bulk_masks(app):
    assert all("*" in v for v in APPS[app].get("/bulk/tckn", params={"mask": "true"}).json()["results"])


@pytest.mark.parametrize("fmt", ["json", "csv", "sql"])
@pytest.mark.parametrize("command", ["template", "export"])
def test_cli_records_are_masked_in_every_format(command, fmt):
    import re
    out = CliRunner().invoke(cli, [command, "tckn", "cardnum", "--count", "5", "--format", fmt, "--mask"]).output
    assert "*" in out and not re.search(r"\d{11}", out)


@pytest.mark.parametrize("locale", ["TR", "UK", "DE", "FR"])
@pytest.mark.parametrize("t", ["camt053", "mt940", "pain001", "sepa_mandate", "sepa_qr", "transaction"])
def test_no_iban_survives_in_bank_documents(t, locale):
    import re
    for _ in range(20):
        raw = str(jutsu.generate(t, locale=locale))
        ibans = re.findall(r"(?<![A-Z0-9])[A-Z]{2}\d{2}[A-Z0-9]{11,30}(?![A-Z0-9])", raw)
        masked = apply_mask(t, raw)
        assert ibans and not [i for i in ibans if i in masked]


def test_us_account_number_in_statement_is_masked():
    assert apply_mask("transaction", "RT:021000021 ACC:314553750922") == "RT:021000021 ACC:********0922"


def test_fhir_names_and_birth_date_are_masked():
    raw = '{"name": [{"family": "Li", "given": ["Noah", "J"]}], "birthDate": "1999-12-28"}'
    masked = apply_mask("fhir_patient", raw)
    assert not any(x in masked for x in ("Li", "Noah", '"J"', "12-28")) and "1999" in masked


@pytest.mark.parametrize("t,value", [
    ("nin", "QQ123456"), ("sgk", "12345678901234567890123456"), ("mac_address", "A4-C3-F0-3D-8E-21"),
    ("mac_address", "a4c3.f03d.8e21"), ("plate", "34ABC123"), ("plate", "KB-389-HB"), ("plate", "30 E 35202"),
    ("ipv4", "not-an-ip"), ("birthdate", "14.05.1990"), ("order_id", "ORD-12"), ("utr", "12345"),
    ("in_pan", "ABCDE"), ("in_gstin", "29ABC"), ("sessionid", "abc12345"),
])
def test_unrecognised_format_is_still_masked(t, value):
    assert "*" in apply_mask(t, value) and value not in apply_mask(t, value)


def test_crashing_rule_fails_closed(monkeypatch):
    monkeypatch.setitem(_MASKERS, "tckn", lambda v: 1 / 0)
    assert apply_mask("tckn", "25123456794") == "*" * 11


def test_unknown_type_is_refused():
    with pytest.raises(MockJutsuError):
        apply_mask("foo", "123")
    r = CliRunner().invoke(cli, ["masker", "foo:123"])
    assert r.exit_code != 0


def test_cli_masker_exit_code_reports_invalid_value():
    assert CliRunner().invoke(cli, ["masker", "tckn:99999"]).exit_code == 1
    assert CliRunner().invoke(cli, ["masker", "tckn:25123456794"]).exit_code == 0


@pytest.mark.parametrize("locale", ["TR", "US", "UK", "DE", "FR", "RU"])
def test_every_type_with_a_rule_is_masked(locale):
    ruled = {t for t in ALL_TYPES if (t in _MASKERS and _MASKERS[t] is not _keep)
             or (t not in _MASKERS and REGULATION_TAGS.get(t, {}).get("mask"))}
    for t in sorted(ruled):
        for _ in range(10):
            raw = str(jutsu.generate(t, locale=locale))
            assert not any(c.isalnum() for c in raw) or apply_mask(t, raw) != raw, (t, raw[:80])


# ── start-api really starts ──────────────────────────────────────────────────

def test_start_api_serves_requests():
    pytest.importorskip("granian")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, "-m", "mockjutsu.cli", "start-api", "--port", str(port)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            if proc.poll() is not None:
                pytest.fail("server exited: " + proc.stdout.read().decode(errors="replace")[-600:])
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/bulk/cardnum?network=amex&count=3", timeout=2) as r:
                    body = json.load(r)
                break
            except OSError:
                time.sleep(0.5)
        else:
            pytest.fail("server did not answer within 30 s")
        assert all(v[:2] in ("34", "37") for v in body["results"])
    finally:
        proc.terminate()
        proc.wait(timeout=15)


def test_start_api_without_server_extra_explains_itself(monkeypatch):
    monkeypatch.setitem(sys.modules, "granian", None)
    r = CliRunner().invoke(cli, ["start-api"])
    assert r.exit_code == 1 and "mockjutsu[server]" in r.output and "Traceback" not in r.output
