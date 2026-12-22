"""The docs once named JMeter functions that do not exist (e.g. __mockjutsu_web on 42 pages)."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]

# getReferenceKey() of every function class in mock-jutsu-jmeter
PLUGIN_FUNCTIONS = {"__mockjutsu", "__mockjutsuMasker"} | {f"__mockjutsu_{n}" for n in (
    "ai automotive aviation banking bankstatement barcode cardphysics comm commerce compliance corporate crypto "
    "cryptofuzz datetime ecommerce edi eventsourcing fido2 financial financial_ext gamedev hardware health identity "
    "intlids iot location markets meta mrz nmea ohlcv oidc payments prometheus regex security social telecom "
    "telemetry tle ubl wallet").split()}
RANGE_WITH_PIPE = re.compile(r"\((?:balance|date_between|ai_sparse_vector):[^).]*\|\d")


def test_documented_jmeter_functions_exist():
    files = [ROOT / "README.md", ROOT / "HOW-TO.md", ROOT / "index.html", *(ROOT / "HOW-TO").rglob("*.html")]
    assert len(files) > 2000
    bad = {}
    for f in files:
        text = f.read_text(encoding="utf-8")
        for name in set(re.findall(r"\$\{(__mockjutsu\w*)", text)) - PLUGIN_FUNCTIONS:
            bad.setdefault(name, f.name)
        if RANGE_WITH_PIPE.search(text):
            bad.setdefault("range written with | instead of ..", f.name)
    assert not bad
