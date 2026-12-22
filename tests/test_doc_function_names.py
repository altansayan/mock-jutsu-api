"""The docs once named JMeter functions that do not exist (e.g. __mockjutsu_web on 42 pages)."""
import functools
import pathlib
import re
from urllib.parse import unquote

ROOT = pathlib.Path(__file__).resolve().parents[1]

# getReferenceKey() of every function class in mock-jutsu-jmeter
PLUGIN_FUNCTIONS = {"__mockjutsu", "__mockjutsuMasker"} | {f"__mockjutsu_{n}" for n in (
    "ai automotive aviation banking bankstatement barcode cardphysics comm commerce compliance corporate crypto "
    "cryptofuzz datetime ecommerce edi eventsourcing fido2 financial financial_ext gamedev hardware health identity "
    "intlids iot location markets meta mrz nmea ohlcv oidc payments prometheus regex security social telecom "
    "telemetry tle ubl wallet").split()}
RANGE_WITH_PIPE = re.compile(r"\((?:balance|date_between|ai_sparse_vector):[^).]*\|\d")


@functools.lru_cache(maxsize=1)
def _docs():
    files = [ROOT / "README.md", ROOT / "HOW-TO.md", ROOT / "index.html", *(ROOT / "HOW-TO").rglob("*.html")]
    return {str(f.relative_to(ROOT)): f.read_text(encoding="utf-8") for f in files}


def test_documented_jmeter_functions_exist():
    assert len(_docs()) > 2000
    bad = {}
    for page, text in _docs().items():
        for name in set(re.findall(r"\$\{(__mockjutsu\w*)", text)) - PLUGIN_FUNCTIONS:
            bad.setdefault(name, page)
        if RANGE_WITH_PIPE.search(text):
            bad.setdefault("range written with | instead of ..", page)
    assert not bad


def test_java_snippets_pass_a_locale():
    """The Java library has no generate(String); six pages showed MockJutsu.generate("ssn")."""
    assert not [page for page, text in _docs().items() if re.search(r'MockJutsu\.generate\("\w+"\)', text)]


def test_readme_links_and_type_counts():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    slugs = {re.sub(r"[^\w\- \ufe0f]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.*?)\s*$", text, re.M)}
    links = {unquote(a) for a in re.findall(r"\]\(#([^)]+)\)", text)}
    assert not links - slugs
    groups = re.findall(r"\((\d+) types\)</b></summary>(.*?)</details>", text, re.S)
    assert len(groups) == 5
    for total, body in groups:
        more = re.search(r"\+(\d+) more", body)
        assert int(total) == body.count("<code>") + int(more[1] if more else 0)
