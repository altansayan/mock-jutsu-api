"""
Every generator parameter with an independent expectation: "did the caller get what was asked for?"

Why: ``network='mastercard'`` once returned Visa numbers and nobody noticed, because the type sweep
only runs with default parameters. The same cases run against the Python core, the CLI, both REST
apps (tests/test_param_effects.py) and the Java / JMeter ports (port_check.py --params).

The expectations are written from the standards / the request itself, never from generator output.
``q`` is the qualifier of the Java and JMeter ports ('|' = range separator); None = not available there.

Export the cases for the ports:
    python tests/spec/param_cases.py cases.tsv [range-separator]
"""
import base64
import datetime
import hashlib
import hmac
import json
import re
import sys

LOCALES = ("TR", "US", "UK", "DE", "FR", "RU")
CASES = []


def case(t, kw, q, check, locale="TR"):
    CASES.append({"id": len(CASES), "t": t, "kw": kw, "q": q, "check": check, "loc": locale})


def full(pattern):
    return lambda v: re.fullmatch(pattern, v) is not None


def between(lo, hi):
    return lambda v: lo <= float(v) <= hi


def dates(lo, hi):
    return lambda v: lo <= datetime.date.fromisoformat(v).isoformat() <= hi


# ── card networks: leading digits and length ─────────────────────────────────
NETWORKS = {
    "visa": r"4\d{15}",
    "mastercard": r"(5[1-5]\d{14}|(222[1-9]|22[3-9]\d|2[3-6]\d\d|27[01]\d|2720)\d{12})",
    "amex": r"3[47]\d{13}",
    "diners": r"3(0|6|8|9)\d{12}",
    "discover": r"(6011\d{12}|64[4-9]\d{13}|65\d{14}|622\d{13})",
    "jcb": r"35(2[89]|[3-8]\d)\d{12}",
    "unionpay": r"(62|81)\d{14}",
    "maestro": r"(5[06-9]|6\d)\d{14}",
    "mir": r"220[0-4]\d{12}",
    "troy": r"(9792|65\d\d)\d{12}",
    "rupay": r"(60|65|81|82|508\d|353\d|356\d)\d{12,14}",
}
for _n, _p in NETWORKS.items():
    for _l in ("TR", "US"):
        case("cardnum", {"network": _n}, _n, full(_p), _l)
    # EMV 3-DS: the Mastercard family reports 00/01/02, everyone else 05/06/07
    case("3ds_eci", {"network": _n}, _n, full("0[012]" if _n in ("mastercard", "maestro") else "0[567]"))
case("cardnum", {"network": "mc"}, "mc", full(NETWORKS["mastercard"]))
case("cardnum", {"network": "MasterCard"}, "MasterCard", full(NETWORKS["mastercard"]))
case("cardnum", {"network": "american express"}, "american express", full(NETWORKS["amex"]))

# ── numeric ranges, both sides and one side ──────────────────────────────────
case("age", {"min": 90, "max": 95}, "90-95", between(90, 95))
case("age", {"min": 3, "max": 5}, "3-5", between(3, 5))
case("age", {"min": 70}, "70-", between(70, 150))
case("age", {"min": 90}, "90-", between(90, 150))
case("age", {"max": 20}, "-20", between(0, 20))
case("age", {"max": 10}, "-10", between(0, 10))
case("balance", {"min": 100, "max": 200}, "100|200", between(100, 200))
case("balance", {"min": -100, "max": -50}, "-100|-50", between(-100, -50))
case("balance", {"min": 1.001, "max": 1.029}, "1.001|1.029", between(1.001, 1.029))
case("balance", {"min": 40000}, "40000|", between(40000, 1e18))
case("balance", {"min": 99999999}, "99999999|", between(99999999, 1e18))
case("balance", {"max": 5}, "|5", between(-1e18, 5))
case("balance", {"max": -5}, "|-5", between(-1e18, -5))

# ── gender: Russian name forms show it without a name list ───────────────────
_FEM_PAT, _MASC_PAT = r"\w+(вна|чна)", r"\w+(вич|ич)"
for _g in ("female", "f", "male", "m"):
    _pat = _FEM_PAT if _g[0] == "f" else _MASC_PAT
    for _l in LOCALES:
        case("patronymic", {"gender": _g}, _g, full(_pat), _l)
    case("fullname", {"gender": _g}, _g, lambda v, p=_pat: re.fullmatch(p, v.split()[1]) is not None, "RU")
    case("lastname", {"gender": _g}, _g,
         full(r"\w+(а|ая)" if _g[0] == "f" else r"\w*[^\Wа]"), "RU")

# ── crypto ───────────────────────────────────────────────────────────────────
case("crypto_address", {"currency": "btc"}, "btc", full(r"[13][1-9A-HJ-NP-Za-km-z]{25,34}|bc1[0-9a-z]{39,59}"))
case("crypto_address", {"currency": "eth"}, "eth", full(r"0x[0-9a-fA-F]{40}"))
case("tx_hash", {"currency": "btc"}, "btc", full(r"[0-9a-f]{64}"))
case("tx_hash", {"currency": "eth"}, "eth", full(r"0x[0-9a-f]{64}"))
case("block_hash", {"currency": "btc"}, "btc", full(r"0{8}[0-9a-f]{56}"))
case("block_hash", {"currency": "eth"}, "eth", full(r"0x[0-9a-f]{64}"))
for _w in (12, 15, 18, 21, 24):
    case("mnemonic", {"words": _w}, str(_w), lambda v, n=_w: len(v.split()) == n)


# ── parcel carriers, check digits included ───────────────────────────────────
def ups(v):
    """jkeen/tracking_number_data ups.json: letters (ASCII−3) mod 10, odd positions ×2, mod 10."""
    if not re.fullmatch(r"1Z[A-Z0-9]{15}\d", v):
        return False
    s = sum((int(c) if c.isdigit() else (ord(c) - 3) % 10) * (1 + i % 2) for i, c in enumerate(v[2:-1]))
    return (s + int(v[-1])) % 10 == 0


def fedex(v):
    """jkeen/tracking_number_data fedex.json, Express 12: weights 3-1-7, mod 11, mod 10."""
    if not re.fullmatch(r"\d{12}", v):
        return False
    return sum(int(d) * w for d, w in zip(v[:11], (3, 1, 7) * 4)) % 11 % 10 == int(v[11])


# published sample numbers — they test the two oracles above
UPS_SAMPLES = ("1Z5R89390357567127", "1Z879E930346834440", "1Z410E7W0392751591", "1Z8V92A70367203024", "1ZXX3150YW44070023")
FEDEX_SAMPLES = ("986578788855", "477179081230", "799531274483", "790535312317", "974367662710")
case("tracking_number", {"carrier": "ups"}, "ups", ups)
case("tracking_number", {"carrier": "fedex"}, "fedex", fedex)
case("tracking_number", {"carrier": "usps"}, "usps", full(r"\d{22}"))
case("tracking_number", {"carrier": "dhl"}, "dhl", full(r"JD\d{9}"))


# ── money, dates, codes ──────────────────────────────────────────────────────
def _jws_contains(text):
    def check(v):
        seen = v
        for part in v.split("."):
            try:
                seen += base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)).decode("utf-8", "replace")
            except ValueError:
                pass
        return text in seen
    return check


case("psd2_consent", {"amount": 12.5}, "12.5", _jws_contains("12.50"))
case("psd2_consent", {"amount": 987654.32}, "987654.32", _jws_contains("987654.32"))
# wide plausibility bands: a pair and its inverse must never be mixed up
for _p, _lo, _hi in (("EUR/USD", .9, 1.4), ("USD/EUR", .7, 1.12), ("USD/TRY", 20, 70), ("TRY/USD", 1 / 70, .05),
                     ("USD/JPY", 100, 190), ("JPY/USD", 1 / 190, .01), ("GBP/USD", 1.0, 1.6)):
    case("forex_rate", {"pair": _p}, _p, between(_lo, _hi))
case("icd10", {"description": True}, "desc", lambda v: re.search(r"[A-Za-z]{4,}", v) is not None)
case("icd10", {"description": False}, "false", full(r"[A-Z]\d[0-9A-Z](\.[0-9A-Z]{1,4})?"))
case("date_between", {"start": "2031-02-03", "end": "2031-02-06"}, "2031-02-03|2031-02-06", dates("2031-02-03", "2031-02-06"))
case("date_between", {"start": "2025-06-01"}, "2025-06-01|", dates("2025-06-01", "9999"))
case("date_between", {"start": "2045-01-01"}, "2045-01-01|", dates("2045-01-01", "9999"))
case("date_between", {"end": "2005-01-01"}, "|2005-01-01", dates("0001", "2005-01-01"))
case("date_between", {"end": "1950-01-01"}, "|1950-01-01", dates("0001", "1950-01-01"))


def _hmac(secret, payload):
    want = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return lambda v: v == want


case("signature", {"secret": "s3", "payload": "hello"}, "s3|hello", _hmac("s3", "hello"))
case("signature", {"payload": "x1"}, "|x1", _hmac("ninja", "x1"))  # documented default key
for _a, _n in {"md5": 32, "sha1": 40, "sha224": 56, "sha256": 64, "sha384": 96, "sha512": 128, "sha3-224": 56,
               "sha3-256": 64, "sha3-384": 96, "sha3-512": 128, "crc32": 8, "adler32": 8, "crc16": 4}.items():
    case("hash", {"algorithm": _a}, _a, full(r"[0-9a-f]{%d}" % _n))
case("color", {"format": "hex"}, "hex", full(r"#[0-9A-Fa-f]{6}"))
case("color", {"format": "rgb"}, "rgb", full(r"rgb\(\d{1,3}, ?\d{1,3}, ?\d{1,3}\)"))
case("color", {"format": "hsl"}, "hsl", full(r"hsl\([\d.]+, ?[\d.]+%, ?[\d.]+%\)"))
case("color", {"format": "name"}, "name", full(r"[A-Za-z ]+"))
for _p in (r"[A-Z]{3}\d{4}", r"[^a-c]{5}", r"(foo|bar)-\d{2,4}"):
    # '|' separates parameters in the ports' syntax, so that pattern is Python-only
    case("reverse_regex", {"pattern": _p}, None if "|" in _p else _p, full(_p))


# ── vectors ──────────────────────────────────────────────────────────────────
def _sparse(dims, nnz):
    def check(v):
        d = json.loads(v)
        return len(d["indices"]) == len(d["values"]) == nnz and 0 <= min(d["indices"]) and max(d["indices"]) < dims
    return check


for _t in ("ai_embedding", "ai_vector"):
    for _d in (8, 100):
        case(_t, {"dims": _d}, str(_d), lambda v, n=_d: len(json.loads(v)) == n)
case("ai_sparse_vector", {"dims": 50, "nnz": 7}, "50|7", _sparse(50, 7))


# ── locale and strict in payment documents ───────────────────────────────────
def _debtor(country):
    def check(v):
        block = v[v.index("<DbtrAcct>"):v.index("</DbtrAcct>")]
        bic = re.search(r"<DbtrAgt>.*?<BICFI>(\w+)</BICFI>", v, re.S).group(1)
        return f"<IBAN>{country}" in block and bic[4:6] == country
    return check


def _strict(v):
    """ISO 9362: 8th character '0' marks a test & training BIC — every BIC in the message."""
    bics = re.findall(r"MOCK[A-Z]{2}[A-Z0-9]{2}", v)
    return len(bics) >= 2 and all(b[7] == "0" for b in bics)


for _l, _c in (("DE", "DE"), ("FR", "FR"), ("UK", "GB")):
    case("pain001", {}, "", _debtor(_c), _l)
    case("sepa_mandate", {}, "", _debtor(_c), _l)
for _t in ("swift_mt103", "pain001", "sepa_mandate"):
    case(_t, {"strict": True}, "strict", _strict, "DE")

# only the Java library takes this one
PORT_ONLY = [("account_type", "Savings", full("Savings")), ("account_type", "Business Checking", full("Business Checking"))]

# (type, parameter, bad value, port qualifier): must be refused, never replaced by a default
INVALID = [
    ("cardnum", "network", "xyz", "xyz"), ("3ds_eci", "network", "xyz", "xyz"),
    ("crypto_address", "currency", "ltc", "ltc"), ("tx_hash", "currency", "ltc", "ltc"),
    ("block_hash", "currency", "ltc", "ltc"), ("tracking_number", "carrier", "tnt", "tnt"),
    ("hash", "algorithm", "sha9", "sha9"), ("color", "format", "cmyk", "cmyk"),
    ("mnemonic", "words", 13, "13"), ("forex_rate", "pair", "XXX/YYY", "XXX/YYY"),
    ("firstname", "gender", "q", "q"), ("lastname", "gender", "q", "q"), ("fullname", "gender", "q", "q"),
    ("patronymic", "gender", "q", "q"), ("cardowner", "gender", "q", "q"),
    ("date_between", "start", "31.12.2020", "31.12.2020|"), ("psd2_consent", "amount", -1, "-1"),
    ("age", "min", -4, "-4-"), ("balance", "min", "nan", "NaN|"), ("balance", "max", "inf", "|Infinity"),
    ("ai_vector", "dims", 0, "0"), ("ai_sparse_vector", "nnz", 99999, "10|11"),
    ("tckn", "network", "amex", "amex"), ("iban", "network", "amex", "amex"),
]


def port_rows(sep="|"):
    """(id, type, locale, qualifier) rows; ids ≥ 10000 are INVALID, ≥ 20000 PORT_ONLY."""
    def q(t, text):
        return text.replace("|", sep) if t in ("balance", "date_between", "ai_sparse_vector", "signature") else text
    for c in CASES:
        if c["q"] is not None:
            yield c["id"], c["t"], c["loc"], q(c["t"], c["q"])
    for i, (t, _p, _v, bad) in enumerate(INVALID):
        yield 10000 + i, t, "TR", q(t, bad)
    for i, (t, qualifier, _c) in enumerate(PORT_ONLY):
        yield 20000 + i, t, "TR", qualifier


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as out:
        for row in port_rows(*sys.argv[2:3]):
            out.write("\t".join(map(str, row)) + "\n")
