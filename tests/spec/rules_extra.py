"""Remaining types: MRZ, IR Pronto/raw, tracking numbers, consent id."""
import re
from . import param_cases
from .fw import rule, no_standard, variants, as_obj

LOC3 = {"TR": "TUR", "US": "USA", "UK": "GBR", "DE": "D", "FR": "FRA", "RU": "RUS"}


@rule(["mrz_td3", "mrz_td1"], "icao", "All ICAO 9303 check digits (doc no, DOB, expiry, composite) valid; line lengths 44×2 / 30×3; charset A–Z0–9<", "ICAO Doc 9303 Part 4 (TD3) / Part 5 (TD1), python 'mrz' checker")
def _(v, loc, kw):
    from mrz.checker.td3 import TD3CodeChecker
    from mrz.checker.td1 import TD1CodeChecker
    o = as_obj(v)
    lines = o["lines"]
    code = "\n".join(lines)
    if not all(re.fullmatch(r"[A-Z0-9<]+", l) for l in lines):
        return "charset"
    chk = TD3CodeChecker(code) if o["mrz_type"] == "TD3" else TD1CodeChecker(code)
    return None if bool(chk) else f"mrz checker: {chk.report.falses if hasattr(chk, 'report') else 'fail'}"


@rule(["mrz_td3", "mrz_td1"], "state", "Issuing state = locale (ICAO 3-letter, Germany = 'D<<')", "ICAO Doc 9303 Part 3 §5 (codes for nationality)")
def _(v, loc, kw):
    o = as_obj(v)
    l = o["lines"][0]
    st = l[2:5].replace("<", "")
    return None if st == LOC3[loc] else f"issuing state {l[2:5]} for {loc}"


@rule("ir_pronto", "pronto", "Pronto learned code: word0 0000, freq word → carrier 25–60 kHz, burst-pair counts match remaining word count", "Philips Pronto CCF/hex format (RemoteCentral 'Pronto IR format')")
def _(v, loc, kw):
    w = [int(x, 16) for x in v.split()]
    if w[0] != 0:
        return "not learned (0000)"
    f = 1_000_000 / (w[1] * 0.241246)
    if not 25_000 <= f <= 60_000:
        return f"carrier {f:.0f} Hz"
    return None if len(w) - 4 == 2 * (w[2] + w[3]) else f"pair count {w[2]}+{w[3]} vs {(len(w) - 4) // 2}"


@rule("ir_raw", "raw", "Pulse list: positive µs values, even count (mark/space pairs) or odd ending with a mark; carrier 30–56 kHz", "LIRC raw mode / IRremote conventions")
def _(v, loc, kw):
    o = as_obj(v)
    p = o.get("pulses") or o.get("raw") or []
    if not p or any(int(x) <= 0 for x in p):
        return "non-positive pulse"
    return None if 30000 <= int(o.get("carrier_hz", 38000)) <= 56000 else "carrier"


variants("tracking_number", [{"carrier": c} for c in ("usps", "ups", "fedex", "dhl")])


@rule("tracking_number", "usps", "USPS IMpb 22 digits, MOD 10 (from right, odd positions ×3) per Pub 199 §4.6; DHL: KAYNAK DOĞRULANMADI", "USPS Publication 199 v29 §4.6 (official PDF)")
def _(v, loc, kw):
    if kw.get("carrier") != "usps":
        return None
    d = v
    if not re.fullmatch(r"\d{22}", d):
        return "len"
    body = d[:-1][::-1]
    s = sum(int(c) * (3 if i % 2 == 0 else 1) for i, c in enumerate(body))
    return None if (10 - s % 10) % 10 == int(d[-1]) else "check digit"


@rule("tracking_number", "ups_fedex", "UPS 1Z + 16, letters (ASCII−3) mod 10, every second ×2, mod 10; FedEx Express 12 digits, weights 3-1-7, mod 11 mod 10", "jkeen/tracking_number_data ups.json / fedex.json (sample numbers in param_cases.py)")
def _(v, loc, kw):
    check = {"ups": param_cases.ups, "fedex": param_cases.fedex}.get(kw.get("carrier"))
    return None if check is None or check(v) else "format or check digit"


no_standard(["consent_id"], "PSD2/Berlin Group consentId serbest metin (≤ 35/256 karakter); format standardı yok")
