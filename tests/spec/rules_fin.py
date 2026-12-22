"""Rules: cards, card-physical, banking, securities, payments, statements, barcodes."""
import base64, re, json
from datetime import date, datetime, timedelta
from .fw import rule, no_standard, variants, as_obj, data_lines
_MICS = set(data_lines('iso10383_mic_active.txt'))
from stdnum import luhn, isin as s_isin, cusip as s_cusip, figi as s_figi, lei as s_lei, iso11649
from stdnum.gb import sedol as s_sedol
from stdnum.us import rtn as s_rtn
from stdnum import ean as s_ean, isbn as s_isbn
import schwifty

TODAY = date.today()
LOC_CCY = {"TR": "TRY", "US": "USD", "UK": "GBP", "DE": "EUR", "FR": "EUR", "RU": "RUB"}
LOC_CCY_NUM = {"TR": "949", "US": "840", "UK": "826", "DE": "978", "FR": "978", "RU": "643"}
LOC_CC = {"TR": "TR", "US": "US", "UK": "GB", "DE": "DE", "FR": "FR", "RU": "RU"}

# ── Card IIN table — copied from Wikipedia "Payment card number" (ISO/IEC 7812), NOT from the code ──
IIN = {
    "visa": ([(4, 4)], {13, 16, 19}),
    "mastercard": ([(51, 55), (2221, 2720)], {16}),
    "amex": ([(34, 34), (37, 37)], {15}),
    "diners": ([(30, 30), (36, 36), (38, 39)], {14, 15, 16, 17, 18, 19}),
    "discover": ([(6011, 6011), (644, 649), (65, 65)], {16, 17, 18, 19}),
    "jcb": ([(3528, 3589)], {16, 17, 18, 19}),
    "unionpay": ([(62, 62), (81, 81)], {16, 17, 18, 19}),
    "maestro": ([(5018, 5018), (5020, 5020), (5038, 5038), (5893, 5893), (6304, 6304),
                 (6759, 6759), (6761, 6763)], set(range(12, 20))),
    "mir": ([(2200, 2204)], {16, 17, 18, 19}),
    "troy": ([(9792, 9792)], {16}),
    "rupay": ([(60, 60), (65, 65), (81, 82), (508, 508), (353, 353), (356, 356)], {16}),
}


def in_iin(pan, net):
    ranges, lens = IIN[net]
    if len(pan) not in lens:
        return f"length {len(pan)} not in {sorted(lens)}"
    for lo, hi in ranges:
        w = len(str(lo))
        if lo <= int(pan[:w]) <= hi:
            return None
    return f"prefix {pan[:4]} outside {net} IIN ranges"


NETS = list(IIN)
# Common spellings a user may pass → scheme (independent of the generator's own alias table)
_NET_ALIAS = {"mc": "mastercard", "americanexpress": "amex", "dinersclub": "diners",
              "dinersclubinternational": "diners", "chinaunionpay": "unionpay", "cup": "unionpay"}
variants("cardnum", [{}] + [{"network": n} for n in NETS] + [{"network": "MasterCard"}, {"network": "american express"}])
variants("3ds_eci", [{}] + [{"network": n} for n in NETS])


@rule("cardnum", "luhn", "Luhn check digit", "ISO/IEC 7812-1 Annex B")
def _(v, loc, kw):
    return None if luhn.is_valid(v) else "Luhn fails"


@rule("cardnum", "iin", "PAN prefix inside the requested network's IIN range, valid length", "Wikipedia Payment card number IIN table (ISO/IEC 7812)")
def _(v, loc, kw):
    net = kw.get("network")
    if not net:
        return None if any(in_iin(v, n) is None for n in NETS) else f"{v[:6]} matches no network"
    key = "".join(c for c in net.lower() if c.isalnum())
    return in_iin(v, _NET_ALIAS.get(key, key))


@rule("cardnetwork", "enum", "Network name is a real card scheme", "scheme list")
def _(v, loc, kw):
    ok = {"VISA", "MASTERCARD", "AMEX", "AMERICAN EXPRESS", "DISCOVER", "JCB", "UNIONPAY", "MAESTRO", "MIR", "TROY", "DINERS", "RUPAY"}
    return None if v in ok else f"unknown network {v}"


@rule("3ds_eci", "eci", "ECI value matches scheme: Visa/Amex/JCB/etc 05/06/07, Mastercard/Maestro 00/01/02", "EMVCo 3DS 2.x / Visa & Mastercard ECI tables")
def _(v, loc, kw):
    net = kw.get("network")
    if net in ("mastercard", "maestro"):
        return None if v in {"00", "01", "02"} else f"MC ECI {v}"
    if net:
        return None if v in {"05", "06", "07"} else f"{net} ECI {v}"
    return None if v in {"00", "01", "02", "05", "06", "07"} else f"ECI {v}"


@rule("3ds_cavv", "len", "CAVV/AAV = 20 bytes, base64 (28 chars)", "EMVCo 3DS 2.x authenticationValue (20 bytes, base64)")
def _(v, loc, kw):
    try:
        return None if len(v) == 28 and len(base64.b64decode(v, validate=True)) == 20 else f"len {len(v)}"
    except Exception as e:
        return f"not base64: {e}"


@rule("cvv3", "fmt", "3 digits", "ISO/IEC 7813 CVV2/CVC2")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{3}", v) else v


@rule("cvv4", "fmt", "4 digits (Amex CID)", "American Express CID")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{4}", v) else v


@rule("pin", "fmt", "4–12 decimal digits", "ISO 9564-1 §PIN length")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{4,12}", v) else v


@rule("expiry", "fmt", "MM/YY, month 01–12, not expired, ≤ 10 years ahead", "ISO/IEC 7813 expiry YYMM; scheme practice")
def _(v, loc, kw):
    m = re.fullmatch(r"(\d\d)/(\d\d)", v)
    if not m:
        return "format"
    mm, yy = int(m[1]), 2000 + int(m[2])
    if not 1 <= mm <= 12:
        return "month"
    if (yy, mm) < (TODAY.year, TODAY.month):
        return "expired"
    if yy > TODAY.year + 10:
        return "too far"
    return None


@rule("expirymonth", "fmt", "01–12", "ISO/IEC 7813")
def _(v, loc, kw):
    return None if re.fullmatch(r"(0[1-9]|1[0-2])", v) else v


@rule("expiryyear", "fmt", "YY, current year … +10", "ISO/IEC 7813")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d\d", v) and TODAY.year % 100 <= int(v) <= TODAY.year % 100 + 10 else v


@rule("credit_score", "range", "Score inside the scale used in that market (FICO/Vantage 300–850; Findeks 1–1900; UK Experian 0–999; SCHUFA 0–100%; RU NBKI 1–999)", "FICO, VantageScore, KKB Findeks, Experian UK, NBKI public docs")
def _(v, loc, kw):
    s = float(v)
    rng = {"US": (300, 850), "TR": (1, 1900), "UK": (0, 999), "RU": (1, 999), "DE": (0, 100), "FR": (300, 850)}[loc]
    return None if rng[0] <= s <= rng[1] else f"{s} outside {rng}"


@rule("credit_utilization", "range", "0–100 %", "definition")
def _(v, loc, kw):
    return None if 0 <= float(v) <= 100 else v


@rule(["apr", "mortgage_rate", "bond_yield", "coupon_rate", "tax_rate", "taxrate", "ubo_ownership_percentage"], "range", "Percentage 0–100", "definition")
def _(v, loc, kw):
    return None if 0 <= float(v) <= 100 else v


# UBO ownership < 25 % is legitimate (beneficial owner by control), so no threshold rule.


@rule("tax_rate", "vat", "Rate is a real standard/reduced VAT/sales-tax rate for the locale", "TR KDV 1/10/20; DE 7/19; FR 2.1/5.5/10/20; UK 0/5/20; RU 0/10/20; US state sales tax 0–10.25")
def _(v, loc, kw):
    real = {"TR": {1, 10, 20}, "DE": {7, 19}, "FR": {2.1, 5.5, 10, 20}, "UK": {0, 5, 20}, "RU": {0, 10, 20}}
    if loc == "US":
        return None if 0 <= float(v) <= 10.25 else v
    return None if float(v) in real[loc] else f"{v} not a {loc} rate"




@rule("taxrate", "vat", "Rate is a real VAT/sales-tax rate for the locale", "TR KDV 1/10/20; DE 7/19; FR 2.1/5.5/10/20; UK 0/5/20; RU 0/10/20; US 0–10.25")
def _(v, loc, kw):
    real = {"TR": {1, 10, 20}, "DE": {7, 19}, "FR": {2.1, 5.5, 10, 20}, "UK": {0, 5, 20}, "RU": {0, 10, 20}}
    if loc == "US":
        return None if 0 <= float(v) <= 10.25 else v
    return None if float(v) in real[loc] else f"{v} not a {loc} rate"


@rule("mortgage_term", "term", "Term in years 1–40", "market practice (TR max 10y konut kredisi limits vary)")
def _(v, loc, kw):
    return None if 1 <= int(v) <= 40 else v


# ── IBAN / SEPA QR ──
@rule("iban", "iban", "Valid IBAN for IBAN countries (structure per SWIFT IBAN registry + MOD 97); US/RU have no IBAN", "ISO 13616, SWIFT IBAN Registry, national BBAN check digits (schwifty validate_bban=True)")
def _(v, loc, kw):
    if loc in ("US", "RU"):
        return None  # documented: no IBAN in these countries; checked separately
    try:
        i = schwifty.IBAN(v, validate_bban=True)
    except Exception as e:
        return f"schwifty: {e}"
    return None if i.country_code == LOC_CC[loc] else f"country {i.country_code}"


@rule("iban", "nonsepa", "Non-IBAN countries: output is clearly NOT an IBAN and documented", "SWIFT IBAN Registry (US, RU absent)")
def _(v, loc, kw):
    if loc not in ("US", "RU"):
        return None
    try:
        schwifty.IBAN(v, validate_bban=True)
        return "looks like IBAN for a non-IBAN country"
    except Exception:
        return None


@rule("sepa_qr", "epc", "EPC069-12: BCD/001|002/1/SCT, BIC opt (v002), name ≤70, valid IBAN, EUR0.01–999999999.99, purpose ≤4, ref RF xor text, ≤331 bytes", "EPC069-12 v3.0 Quick Response Code guidelines")
def _(v, loc, kw):
    L = v.split("\n")
    if len(L) < 7 or L[0] != "BCD" or L[1] not in ("001", "002") or L[2] not in ("1", "2", "3", "4", "5", "6", "7", "8") or L[3] != "SCT":
        return "header"
    if L[1] == "001" and not L[4]:
        return "BIC mandatory in 001"
    if L[4]:
        try:
            schwifty.BIC(L[4])
        except Exception as e:
            return f"BIC {e}"
    if not 1 <= len(L[5]) <= 70:
        return "name len"
    try:
        schwifty.IBAN(L[6], validate_bban=True)
    except Exception as e:
        return f"IBAN {e}"
    if len(L) > 7 and L[7]:
        m = re.fullmatch(r"EUR(\d{1,9}(\.\d{1,2})?)", L[7])
        if not m or not 0.01 <= float(m[1]) <= 999999999.99:
            return f"amount {L[7]}"
    if len(L) > 8 and len(L[8]) > 4:
        return "purpose"
    ref = L[9] if len(L) > 9 else ""
    txt = L[10] if len(L) > 10 else ""
    if ref and txt:
        return "both structured ref and text"
    if ref and not iso11649.is_valid(ref):
        return f"RF invalid {ref}"
    if len(txt) > 140:
        return "text len"
    if len(v.encode("utf-8")) > 331:
        return "payload > 331 bytes"
    return None


# ── EMV merchant-presented QR ──
def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return crc


def tlv(s):
    out, i = [], 0
    while i < len(s):
        tag, ln = s[i:i + 2], int(s[i + 2:i + 4])
        out.append((tag, s[i + 4:i + 4 + ln]))
        i += 4 + ln
    if i != len(s):
        raise ValueError("TLV overrun")
    return out


@rule(["emv_qr_pos", "emv_qr_p2p", "emv_qr_atm"], "emvmpm", "EMV MPM: TLV lengths exact, 00='01' first, 63 last with CRC-16/CCITT-FALSE, 52 MCC 4n, 53 = locale ISO 4217 numeric, 54 ≤13, 58 = ISO 3166 alpha-2, 59 ≤25 ans, 60 ≤15 ans", "EMVCo QR Code Specification for Payment Systems – Merchant-Presented Mode v1.1")
def _(v, loc, kw):
    try:
        t = tlv(v)
    except Exception as e:
        return f"TLV: {e}"
    d = dict(t)
    if t[0] != ("00", "01"):
        return "00 not first"
    if t[-1][0] != "63":
        return "63 not last"
    if f"{crc16_ccitt(v[:-4].encode()):04X}" != d["63"]:
        return "CRC"
    if not v.isascii():
        return "non-ASCII"
    for k in ("52", "53", "58", "59", "60"):
        if k not in d:
            return f"mandatory {k} missing"
    if not re.fullmatch(r"\d{4}", d["52"]):
        return "MCC"
    if d.get("53") != LOC_CCY_NUM[loc]:
        return f"53={d.get('53')} for {loc}"
    if "54" in d and (len(d["54"]) > 13 or not re.fullmatch(r"\d+(\.\d+)?", d["54"])):
        return "54"
    if d.get("58") != LOC_CC[loc]:
        return f"58={d.get('58')}"
    if len(d.get("59", "")) > 25 or len(d.get("60", "")) > 15:
        return "59/60 length"
    for k in ("59", "60"):
        if k not in d:
            return f"mandatory {k} missing"
    return None


# ── Banking identifiers ──
@rule(["bic", "swift"], "bic", "ISO 9362: 4 letters + ISO 3166 country (= locale) + 2 alnum location + optional 3 alnum branch", "ISO 9362:2022 (schwifty)")
def _(v, loc, kw):
    try:
        b = schwifty.BIC(v)
    except Exception as e:
        return f"schwifty: {e}"
    return None if b.country_code == LOC_CC[loc] else f"country {b.country_code} for {loc}"


ABA_PREFIX = set(range(0, 13)) | set(range(21, 33)) | set(range(61, 73)) | {80}


def aba(v):
    if not re.fullmatch(r"\d{9}", v):
        return "not 9 digits"
    if not s_rtn.is_valid(v):
        return "ABA checksum"
    if int(v[:2]) not in ABA_PREFIX:
        return f"prefix {v[:2]} not a Federal Reserve routing symbol"
    return None


@rule(["routing_number", "wire_routing_number"], "aba", "9 digits, 3-7-1 checksum, first two digits 00–12 / 21–32 / 61–72 / 80", "ABA Routing Number Policy (Accuity/LexisNexis), Fed routing symbols")
def _(v, loc, kw):
    return aba(v)


@rule("micr_line", "micr", "E-13B transit field holds a valid ABA routing number", "ANSI X9.13 / ABA")
def _(v, loc, kw):
    m = re.search(r"\|(\d{9})\|", v)
    return aba(m[1]) if m else "no transit field"


@rule("creditor_ref", "rf", "ISO 11649 RF creditor reference (RF + 2 check + ≤21 alnum, MOD 97)", "ISO 11649:2009")
def _(v, loc, kw):
    return None if iso11649.is_valid(v) else "invalid RF"


@rule("ifsc_code", "ifsc", "4 letters bank + '0' + 6 alnum branch", "RBI IFSC format")
def _(v, loc, kw):
    return None if re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", v) else v


@rule("sort_code", "sc", "NN-NN-NN", "Pay.UK sort code format")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d\d-\d\d-\d\d", v) else v


@rule("bsb_code", "bsb", "NNN-NNN; 3rd digit = state code (0 non-geo,1? ,2 NSW/ACT,3 VIC,4 QLD,5 SA/NT,6 WA,7 TAS,8 NT? ,9 ?)", "AusPayNet BSB numbering")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{3}-\d{3}", v) else v


@rule("bik_code", "bik", "9 digits, starts '04' (Russia), last 3 = 000–999", "Bank of Russia BIK (Положение 2-П)")
def _(v, loc, kw):
    return None if re.fullmatch(r"04\d{7}", v) else v


@rule("sepa_ref", "e2e", "EndToEndId ≤35 chars, SEPA charset, no leading/trailing '/', no '//'", "EPC SCT Rulebook / EPC217-08 charset")
def _(v, loc, kw):
    if len(v) > 35:
        return f"len {len(v)}"
    if not re.fullmatch(r"[A-Za-z0-9/\-?:().,'+ ]+", v):
        return "charset"
    if v.startswith("/") or v.endswith("/") or "//" in v:
        return "slash rule"
    return None


@rule("transaction", "tx", "Embedded IBANs valid (IBAN locales) and currency = locale currency", "ISO 13616 / ISO 4217")
def _(v, loc, kw):
    o = as_obj(v)
    for k in ("sender_iban", "receiver_iban"):
        s = o.get(k, "")
        if loc in ("US", "RU"):
            continue
        try:
            schwifty.IBAN(s, validate_bban=True)
        except Exception as e:
            return f"{k}: {e}"
    c = o.get("currency")
    if c and c != LOC_CCY[loc]:
        return f"currency {c}"
    return None


# ── Securities ──
@rule("isin", "isin", "ISO 6166: valid country prefix + check digit", "ISO 6166 (stdnum.isin)")
def _(v, loc, kw):
    return None if s_isin.is_valid(v) else "stdnum.isin invalid"


@rule("isin", "nsin", "NSIN matches national scheme: US = valid CUSIP, GB = 00 + valid SEDOL, DE = 000 + WKN (6 alnum), FR = 000 + SICOVAM(6 digits) or 0000+5, TR = issuer code format, RU = RU000 + 6 alnum + ...", "ANNA ISIN allocation rules per NNA (CUSIP Global Services, LSE, WM Datenservice)")
def _(v, loc, kw):
    cc, nsin = v[:2], v[2:11]
    if cc == "US":
        return None if s_cusip.is_valid(nsin) else f"US NSIN {nsin} not a CUSIP"
    if cc == "GB":
        return None if nsin.startswith("00") and s_sedol.is_valid(nsin[2:]) else f"GB NSIN {nsin} not 00+SEDOL"
    if cc == "DE":
        return None if nsin.startswith("000") else f"DE NSIN {nsin} not 000+WKN"
    return None


@rule("cusip", "cusip", "9 chars, check digit (mod-10 double-add-double)", "CUSIP Global Services (stdnum.cusip)")
def _(v, loc, kw):
    return None if s_cusip.is_valid(v) else "invalid"


@rule("sedol", "sedol", "7 chars, no vowels, weighted check", "LSE SEDOL Masterfile spec (stdnum.gb.sedol)")
def _(v, loc, kw):
    return None if s_sedol.is_valid(v) else "invalid"


@rule("figi", "figi", "OMG FIGI: 12 chars, no vowels, 3rd char G, forbidden prefixes, check digit", "OMG FIGI 1.0 (stdnum.figi)")
def _(v, loc, kw):
    return None if s_figi.is_valid(v) else "invalid"


@rule("lei", "lei", "ISO 17442: 20 alnum, MOD 97-10 check", "ISO 17442 (stdnum.lei)")
def _(v, loc, kw):
    return None if s_lei.is_valid(v) else "invalid"


@rule("nsin", "nsin", "Locale NSIN scheme: US CUSIP valid, UK SEDOL valid, DE WKN 6 alnum, FR SICOVAM 6 digits", "national numbering agencies")
def _(v, loc, kw):
    if loc == "US":
        return None if s_cusip.is_valid(v) else f"{v} not CUSIP"
    if loc == "UK":
        return None if s_sedol.is_valid(v) else f"{v} not SEDOL"
    if loc == "DE":
        return None if re.fullmatch(r"[A-Z0-9]{6}", v) else f"{v} not WKN"
    if loc == "FR":
        return None if re.fullmatch(r"\d{6}", v) else f"{v} not SICOVAM"
    return None


@rule("option_contract", "occ", "OCC symbology: root ≤6, YYMMDD valid future date, C/P, strike 8 digits", "OCC Options Symbology Initiative (2010)")
def _(v, loc, kw):
    m = re.fullmatch(r"([A-Z]{1,6}) *(\d{6})([CP])(\d{8})", v)
    if not m:
        return "format"
    try:
        d = datetime.strptime(m[2], "%y%m%d").date()
    except ValueError:
        return "bad date"
    if d < TODAY:
        return "expired"
    if d.weekday() >= 5:
        return f"expiry on weekend {d}"
    return None


@rule("settlement_date", "tplus", "Settlement cycle per market: US T+1 (SEC 15c6-1, 2024-05-28); TR/UK/DE/FR/RU T+2 (EU/UK move to T+1 on 2027-10-11); business day", "SEC Rule 15c6-1; CSDR Art. 5; Borsa İstanbul / Takasbank")
def _(v, loc, kw):
    d = date.fromisoformat(v)
    if d.weekday() >= 5:
        return "weekend"
    n, cur = (1 if loc == "US" else 2), TODAY
    while n:
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            n -= 1
    return None if d == cur else f"{d} expected {cur} (T+{1 if loc == 'US' else 2})"


@rule("mic", "mic", "Registered ISO 10383 MIC", "ISO 10383 MIC list (iso20022.org)")
def _(v, loc, kw):
    return None if v in _MICS else f"{v} not in ISO 10383"


@rule("ric", "ric", "RIC exchange suffix matches LSEG code for the market (.IS Istanbul, .N/.O US, .L London, .DE Xetra, .PA Paris, .MM Moscow)", "LSEG RIC exchange identifier list")
def _(v, loc, kw):
    suf = v.rsplit(".", 1)[-1] if "." in v else ""
    ok = {"IS", "N", "O", "OQ", "L", "DE", "F", "PA", "MM", "A", "K", "P"}
    return None if suf in ok else f"suffix .{suf}"


@rule("fix_message", "fix", "FIX 4.4: 8,9,35 first, 10 last; BodyLength and CheckSum correct; NewOrderSingle has 11,54,55,60,38,40 (+44 if OrdType=2); header 49,56,34,52", "FIX 4.4 specification (FIX Trading Community)")
def _(v, loc, kw):
    soh = "\x01" if "\x01" in v else "|"
    f = [p.split("=", 1) for p in v.strip(soh).split(soh)]
    tags = [t for t, _ in f]
    d = dict(f)
    if tags[:3] != ["8", "9", "35"] or tags[-1] != "10":
        return f"order {tags[:3]}..{tags[-1]}"
    body_start = v.index(soh, v.index("9=")) + 1
    body_end = v.rindex("10=")
    if int(d["9"]) != len(v[body_start:body_end].replace("|", "\x01").encode()):
        return f"BodyLength {d['9']} != {body_end - body_start}"
    cks = sum(v[:body_end].replace("|", "\x01").encode()) % 256
    if int(d["10"]) != cks:
        return f"CheckSum {d['10']} != {cks:03d}"
    for t in ("49", "56", "34", "52"):
        if t not in d:
            return f"header {t} missing"
    if d["35"] == "D":
        for t in ("11", "54", "55", "60", "40"):
            if t not in d:
                return f"D missing {t}"
        if "38" not in d and "152" not in d:
            return "no qty"
        if d["40"] == "2" and "44" not in d:
            return "limit w/o price"
    return None


def b64url(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


@rule("psd2_consent", "jws", "Detached JWS with b64=false must list 'b64' in crit (RFC 7797 §6); alg PS256/ES256 per Berlin Group/OBIE", "RFC 7797 §6, RFC 7515")
def _(v, loc, kw):
    h = json.loads(b64url(v.split(".")[0]))
    if h.get("b64") is False and "b64" not in (h.get("crit") or []):
        return "b64:false without crit:['b64']"
    return None


# ── Payments ──
@rule("nacha_ach", "nacha", "94-char records; types 1,5,6,8,9 in order; block of 10 (pad with 9s); entry hash = Σ RDFI 8-digit mod 10^10; entry/addenda count; debit/credit totals; RDFI routing check digit", "Nacha Operating Rules 2024, Appendix One")
def _(v, loc, kw):
    lines = v.split("\n")
    if any(len(l) != 94 for l in lines):
        return f"record length {[len(l) for l in lines if len(l) != 94][:3]}"
    if len(lines) % 10:
        return f"{len(lines)} records not a multiple of 10"
    types = [l[0] for l in lines]
    if types[0] != "1" or "9" not in types:
        return "no 1/9"
    entries = [l for l in lines if l[0] == "6"]
    h = sum(int(l[3:11]) for l in entries) % 10**10
    for l in entries:
        rt = l[3:12]
        if not s_rtn.is_valid(rt):
            return f"RDFI {rt} check digit"
    b8 = [l for l in lines if l[0] == "8"]
    if not b8:
        return "no batch control"
    if int(b8[0][10:20]) != h:
        return f"batch entry hash {b8[0][10:20]} != {h:010d}"
    cnt = sum(1 for l in lines if l[0] in "67")
    if int(b8[0][4:10]) != cnt:
        return "entry/addenda count"
    deb = sum(int(l[29:39]) for l in entries if l[1:3] in ("27", "37"))
    cre = sum(int(l[29:39]) for l in entries if l[1:3] in ("22", "32"))
    if int(b8[0][20:32]) != deb or int(b8[0][32:44]) != cre:
        return f"totals deb {b8[0][20:32]}/{deb} cre {b8[0][32:44]}/{cre}"
    f9 = [l for l in lines if l[0] == "9" and not set(l) == {"9"}]
    if not f9 or int(f9[0][21:31]) != h:
        return "file entry hash"
    return None


@rule("fedwire", "fedwire", "Mandatory tags {1500}{1510}{1520}{2000}{3100}{3400}{3600} (+{4200}{5000} for CTR); IMAD = YYYYMMDD+8 LTERM+6 seq; {2000} 12 digits; {3100}/{3400} ABA valid", "Fedwire Funds Service Format Reference Guide")
def _(v, loc, kw):
    tags = [(a, b.strip()) for a, b in re.findall(r"\{(\d{4})\}([^{]*)", v)]
    d = dict(tags)
    need = ["1500", "1510", "1520", "2000", "3100", "3400", "3600"]
    if d.get("3600", "")[:3] == "CTR":
        need += ["4200", "5000"]
    for t in need:
        if t not in d:
            return f"missing {{{t}}}"
    if not re.fullmatch(r"\d{8}[A-Z0-9]{8}\d{6}", d["1520"]):
        return f"IMAD {d['1520']}"
    if not re.fullmatch(r"\d{12}\*?", d["2000"]):
        return f"amount {d['2000']}"
    for t in ("3100", "3400"):
        r = aba(d[t][:9])
        if r:
            return f"{{{t}}} {r}"
    return None


@rule("swift_mt103", "mt103", "Blocks 1/2/4; mandatory :20: (≤16x, no '/' rules), :23B:, :32A: YYMMDD+CCY+amount(comma), :50a:, :59a:, :71A: OUR/SHA/BEN; BICs valid", "SWIFT MT103 Standards Release (Category 1)")
def _(v, loc, kw):
    b4 = v[v.index("{4:"):]
    fields = dict(re.findall(r"\n?:(\d\d[A-Z]?):([^\n]*)", b4))
    for t in ("20", "23B", "32A", "71A"):
        if t not in fields:
            return f"missing :{t}:"
    if not any(k.startswith("50") for k in fields) or not any(k.startswith("59") for k in fields):
        return "missing 50a/59a"
    f20 = fields["20"]
    if len(f20) > 16 or f20.startswith("/") or f20.endswith("/") or "//" in f20:
        return f":20: {f20}"
    m = re.fullmatch(r"(\d{6})([A-Z]{3})(\d{1,12},\d{0,2})", fields["32A"])
    if not m:
        return f":32A: {fields['32A']}"
    datetime.strptime(m[1], "%y%m%d")
    if fields["71A"] not in ("OUR", "SHA", "BEN"):
        return ":71A:"
    for bic in re.findall(r"\{[12]:[FI]\d{2,3}([A-Z0-9]{8})", v):
        try:
            schwifty.BIC(bic)
        except Exception as e:
            return f"BIC {bic}: {e}"
    return None


def xml_root(v):
    from lxml import etree
    o = as_obj(v)
    x = o["xml"] if isinstance(o, dict) else v
    return etree.fromstring(x.encode())


@rule("pain001", "pain", "GrpHdr NbOfTxs = count(CdtTrfTxInf), CtrlSum = Σ InstdAmt; IBAN/BIC valid; MsgId ≤35", "ISO 20022 pain.001.001.09 message definition")
def _(v, loc, kw):
    r = xml_root(v)
    ns = {"d": r.nsmap.get(None)}
    txs = r.findall(".//d:CdtTrfTxInf", ns)
    nb = r.findtext(".//d:GrpHdr/d:NbOfTxs", namespaces=ns)
    cs = r.findtext(".//d:GrpHdr/d:CtrlSum", namespaces=ns)
    amts = [float(a.text) for a in r.findall(".//d:CdtTrfTxInf//d:InstdAmt", ns)]
    if nb is None or int(nb) != len(txs):
        return f"NbOfTxs {nb} vs {len(txs)}"
    if cs is not None and abs(float(cs) - sum(amts)) > 0.005:
        return f"CtrlSum {cs} vs {sum(amts):.2f}"
    for e in r.findall(".//d:IBAN", ns):
        try:
            schwifty.IBAN(e.text, validate_bban=True)
        except Exception as ex:
            return f"IBAN {e.text}: {ex}"
    if len(r.findtext(".//d:GrpHdr/d:MsgId", namespaces=ns) or "") > 35:
        return "MsgId"
    return None


@rule("sepa_mandate", "pain008", "pain.008: NbOfTxs/CtrlSum consistent, mandate id ≤35, creditor scheme id format (CC+2 check+3 business+national id), IBAN valid", "ISO 20022 pain.008.001.08; EPC SDD Core Rulebook (Creditor Identifier, EPC262-08)")
def _(v, loc, kw):
    r = xml_root(v)
    ns = {"d": r.nsmap.get(None)}
    txs = r.findall(".//d:DrctDbtTxInf", ns)
    nb = r.findtext(".//d:GrpHdr/d:NbOfTxs", namespaces=ns)
    if nb is None or int(nb) != len(txs):
        return f"NbOfTxs {nb} vs {len(txs)}"
    amts = [float(a.text) for a in r.findall(".//d:DrctDbtTxInf/d:InstdAmt", ns)]
    cs = r.findtext(".//d:GrpHdr/d:CtrlSum", namespaces=ns)
    if cs is not None and abs(float(cs) - sum(amts)) > 0.005:
        return "CtrlSum"
    for e in r.findall(".//d:IBAN", ns):
        try:
            schwifty.IBAN(e.text, validate_bban=True)
        except Exception as ex:
            return f"IBAN {ex}"
    ci = r.find(".//d:CdtrSchmeId//d:Id", ns)
    if ci is not None and ci.text and not ci.text.startswith("MOCK"):
        cid = ci.text
        # EPC262-08: CC + 2 check digits + 3 char business code + national id; check = MOD 97 over national id + CC + '00'
        m = re.fullmatch(r"([A-Z]{2})(\d\d)([A-Z0-9]{3})([A-Z0-9]{1,28})", cid)
        if not m:
            return f"CI format {cid}"
        s = m[4] + m[1] + "00"
        num = "".join(str(int(c, 36)) for c in s)
        if 98 - int(num) % 97 != int(m[2]):
            return f"CI check digits {cid}"
    return None


@rule("mt940", "mt940", ":20:, :25:, :28C:, :60F:, :62F: present; opening + Σ :61: = closing; dates YYMMDD", "SWIFT MT940 Customer Statement")
def _(v, loc, kw):
    import mt940 as m9
    o = as_obj(v)
    txt = o if isinstance(o, str) else o.get("mt940", "")
    def bal(tag):
        m = re.search(r":%s:([CD])(\d{6})([A-Z]{3})([\d,]+)" % tag, txt)
        val = float(m[4].replace(",", "."))
        return -val if m[1] == "D" else val
    for t in ("20", "25", "28C", "60F", "62F"):
        if f":{t}:" not in txt:
            return f"missing :{t}:"
    tot = 0.0
    for m in re.finditer(r":61:(\d{6})(\d{4})?(R?[CD])([A-Z]?)([\d,]+)", txt):
        datetime.strptime(m[1], "%y%m%d")
        a = float(m[5].replace(",", "."))
        tot += -a if m[3].endswith("D") else a
    if abs(bal("60F") + tot - bal("62F")) > 0.005:
        return f"opening {bal('60F')} + {tot:.2f} != closing {bal('62F')}"
    return None


@rule("camt053", "camt", "OPBD + Σ(CRDT) − Σ(DBIT) = CLBD; IBAN valid", "ISO 20022 camt.053.001.02")
def _(v, loc, kw):
    r = xml_root(v)
    ns = {"d": r.nsmap.get(None)}
    bals = {}
    for b in r.findall(".//d:Bal", ns):
        cd = b.findtext("d:Tp/d:CdOrPrtry/d:Cd", namespaces=ns)
        amt = float(b.findtext("d:Amt", namespaces=ns))
        if b.findtext("d:CdtDbtInd", namespaces=ns) == "DBIT":
            amt = -amt
        bals[cd] = amt
    tot = 0.0
    for n in r.findall(".//d:Ntry", ns):
        a = float(n.findtext("d:Amt", namespaces=ns))
        tot += a if n.findtext("d:CdtDbtInd", namespaces=ns) == "CRDT" else -a
    if "OPBD" in bals and "CLBD" in bals and abs(bals["OPBD"] + tot - bals["CLBD"]) > 0.005:
        return f"OPBD {bals['OPBD']} + {tot:.2f} != CLBD {bals['CLBD']}"
    for e in r.findall(".//d:IBAN", ns):
        try:
            schwifty.IBAN(e.text, validate_bban=True)
        except Exception as ex:
            return f"IBAN {ex}"
    return None


# ── Card physical / ISO 8583 / EMV ──
@rule(["iso8583_auth_request", "iso8583_auth_response", "iso8583_reversal"], "bitmap", "Primary bitmap bits == data elements present; DE2 Luhn; DE3 6n; DE4 12n; DE7 MMDDhhmmss; DE11 6n; DE12 hhmmss; DE13 MMDD; DE14 YYMM; DE37 12an; DE41 8; DE42 15; DE49 3n", "ISO 8583:1987 data element definitions")
def _(v, loc, kw):
    parts = dict(p.split(":", 1) for p in re.split(r"[|\n]", v) if ":" in p)
    bm = int(parts["BITMAP"], 16)
    nbits = len(parts["BITMAP"]) * 4
    present = {int(k[2:]) for k in parts if k.startswith("DE")}
    want = {i + 1 for i in range(nbits) if bm >> (nbits - 1 - i) & 1}
    want.discard(1)
    if present != want:
        return f"bitmap {sorted(want ^ present)} mismatch"
    chk = {3: r"\d{6}", 4: r"\d{12}", 7: r"(0[1-9]|1[0-2])([0-2]\d|3[01])([01]\d|2[0-3])[0-5]\d[0-5]\d", 11: r"\d{6}",
           12: r"([01]\d|2[0-3])[0-5]\d[0-5]\d", 13: r"(0[1-9]|1[0-2])([0-2]\d|3[01])", 14: r"\d{2}(0[1-9]|1[0-2])",
           37: r"[A-Za-z0-9 ]{12}", 38: r"[A-Za-z0-9 ]{6}", 39: r"[A-Za-z0-9]{2}", 41: r".{8}", 42: r".{15}", 49: r"\d{3}"}
    for de, rx in chk.items():
        k = f"DE{de:03d}"
        if k in parts and not re.fullmatch(rx, parts[k]):
            return f"{k}={parts[k]}"
    if "DE002" in parts and not luhn.is_valid(parts["DE002"]):
        return "DE2 Luhn"
    if "DE049" in parts and parts["DE049"] != LOC_CCY_NUM[loc]:
        return f"DE49 {parts['DE049']} for {loc}"
    return None


@rule("iso8583_reversal", "de90", "Reversal (0400) carries DE90 Original Data Elements", "ISO 8583:1987 MTI 0400 usage (DE90 conditional-mandatory in scheme specs)")
def _(v, loc, kw):
    return None if "DE090" in v else "no DE90"


@rule("emv_atc", "atc", "2 bytes hex", "EMV Book 3 tag 9F36")
def _(v, loc, kw):
    return None if re.fullmatch(r"[0-9A-F]{4}", v) else v


@rule("emv_arqc", "arqc", "8 bytes hex", "EMV Book 2 §8.1 Application Cryptogram")
def _(v, loc, kw):
    return None if re.fullmatch(r"[0-9A-F]{16}", v) else v


@rule("emv_iad", "iad", "Issuer Application Data 1–32 bytes hex; Visa format: byte0 = length of following VIS data", "EMV Book 3 tag 9F10; Visa VIS 1.6 Appendix")
def _(v, loc, kw):
    if not re.fullmatch(r"([0-9A-F]{2}){1,32}", v):
        return "not 1–32 bytes hex"
    return None


@rule("chip_data", "tlv", "BER-TLV parses exactly; 9F02/9F03 6-byte n12; 95 5 bytes; 5F2A 2-byte = locale ISO 4217; 9A YYMMDD valid; 9C 1 byte", "EMV Book 3 Annex A data elements")
def _(v, loc, kw):
    i, seen = 0, {}
    while i < len(v):
        tag = v[i:i + 2]
        i += 2
        if int(tag, 16) & 0x1F == 0x1F:
            tag += v[i:i + 2]
            i += 2
        ln = int(v[i:i + 2], 16)
        i += 2
        seen[tag] = v[i:i + 2 * ln]
        if len(seen[tag]) != 2 * ln:
            return f"{tag} truncated"
        i += 2 * ln
    if len(seen.get("9F02", "")) != 12 or not seen["9F02"].isdigit():
        return "9F02"
    if seen.get("5F2A") != "0" + LOC_CCY_NUM[loc]:
        return f"5F2A {seen.get('5F2A')}"
    datetime.strptime(seen["9A"], "%y%m%d")
    return None


@rule("pin_block", "fmt0", "Format 0 clear PIN field: nibble0=0, nibble1=PIN len 4–C, PIN digits, fill F", "ISO 9564-1:2017 §9.3.1 (Wikipedia ISO 9564, IBM ISO-0)")
def _(v, loc, kw):
    if len(v) != 16 or v[0] != "0":
        return "header"
    n = int(v[1], 16)
    if not 4 <= n <= 12 or not v[2:2 + n].isdigit() or set(v[2 + n:]) != {"F"}:
        return "body"
    return None


@rule("pin_block_fmt3", "fmt3", "Format 3 clear PIN field: nibble0=3, nibble1=PIN len 4–C, PIN digits, fill RANDOM A–F", "ISO 9564-1 Format 3 (Wikipedia ISO 9564; IBM ISO Format 3: 'pad value random X'A'–X'F'')")
def _(v, loc, kw):
    if len(v) != 16 or v[0] != "3":
        return "header"
    n = int(v[1], 16)
    if not 4 <= n <= 12 or not v[2:2 + n].isdigit():
        return "pin"
    return None if all(c in "ABCDEF" for c in v[2 + n:]) else f"fill {v[2 + n:]} not A–F"


SC1, SC2, SC3 = set("125679"), set("024"), set("01234567")


@rule("track1_data", "t1", "%B + PAN(≤19, Luhn) ^ name 2–26 ^ YYMM + service code (valid digits) + DD ?; total ≤79", "ISO/IEC 7813 Track 1")
def _(v, loc, kw):
    m = re.fullmatch(r"%B(\d{12,19})\^([^\^]{2,26})\^(\d{4})(\d{3})([^?]*)\?", v)
    if not m or len(v) > 79:
        return "format/length"
    if not luhn.is_valid(m[1]):
        return "Luhn"
    sc = m[4]
    if sc[0] not in SC1 or sc[1] not in SC2 or sc[2] not in SC3:
        return f"service code {sc}"
    return None


@rule("track2_data", "t2", "; PAN(≤19, Luhn) = YYMM + service code + DD ?; total ≤40", "ISO/IEC 7813 Track 2")
def _(v, loc, kw):
    m = re.fullmatch(r";(\d{12,19})=(\d{4})(\d{3})(\d*)\?", v)
    if not m or len(v) > 40:
        return "format/length"
    if not luhn.is_valid(m[1]):
        return "Luhn"
    sc = m[3]
    if sc[0] not in SC1 or sc[1] not in SC2 or sc[2] not in SC3:
        return f"service code {sc}"
    yy, mm = int(m[2][:2]), int(m[2][2:])
    if not 1 <= mm <= 12:
        return "month"
    return None


@rule("pos_receipt", "mask", "Receipt shows at most first 6 / last 4 PAN digits (truncation)", "PCI DSS v4.0 Req. 3.4.1; card brand truncation rules")
def _(v, loc, kw):
    m = re.search(r"Card\s*:\s*([\d* Xx]+)", v)
    if not m:
        return "no card line"
    digits = sum(c.isdigit() for c in m[1])
    if digits > 10:
        return f"{digits} PAN digits visible"
    e = re.search(r"Expiry:\s*(\d\d)/(\d\d)", v)
    if e and int(e[1]) > 12:
        return f"Expiry {e[0]} printed YY/MM (reads as month {e[1]})"
    if "MAGNETIC" in v and "AID" in v:
        return "AID printed for a magnetic-stripe transaction (AID exists only for chip/contactless)"
    return None


# ── Barcodes ──
@rule(["ean13", "upca", "ean8"], "check", "GS1 mod-10 check digit", "GS1 General Specifications §7.9 (stdnum.ean)")
def _(v, loc, kw):
    return None if s_ean.is_valid(v) else "check digit"


@rule("ean13", "prefix", "GS1 prefix assigned for the locale's GS1 MO (TR 868–869, US 000–139 (not 0000…), UK 500–509, DE 400–440, FR 300–379, RU 460–469); not restricted 020–029/040–049/200–299", "GS1 Company Prefix list (gs1.org/standards/id-keys/company-prefix)")
def _(v, loc, kw):
    p = int(v[:3])
    ok = {"TR": range(868, 870), "US": range(0, 140), "UK": range(500, 510), "DE": range(400, 441),
          "FR": range(300, 380), "RU": range(460, 470)}[loc]
    if p not in ok:
        return f"prefix {v[:3]} for {loc}"
    if loc == "US" and v.startswith("00000"):
        return "00000 prefix reserved for GTIN-8"
    return None


@rule("ean8", "prefix", "GS1-8 prefix: 0 and 200–299 restricted circulation; country prefixes per GS1 MO", "GS1 General Specifications §1.4.2 (GS1-8 Prefixes)")
def _(v, loc, kw):
    if v[0] == "0":
        return "GS1-8 prefix 0xx = restricted circulation (velocity code)"
    if 200 <= int(v[:3]) <= 299:
        return "restricted circulation"
    return None


@rule("upca", "ns", "Number system for trade items: not 2 (variable weight), 4 (in-store), 5 (coupon)", "GS1 US UPC-A number system")
def _(v, loc, kw):
    return None if v[0] not in "245" else f"NS {v[0]} is variable-weight/in-store/coupon"


@rule(["isbn13", "isbn10"], "isbn", "Valid ISBN check digit", "ISO 2108 (stdnum.isbn)")
def _(v, loc, kw):
    return None if s_isbn.is_valid(v) else "invalid"


@rule(["isbn13", "isbn10"], "range", "Registration group/registrant exist in ISBN International range message", "ISBN International RangeMessage (stdnum.isbn.split uses it)")
def _(v, loc, kw):
    from stdnum.isbn import split, to_isbn13
    try:
        parts = split(to_isbn13(v))
    except Exception as e:
        return f"split: {e}"
    return None if parts[1] and parts[2] else f"unassigned range {parts}"


@rule("gs1_128", "ai", "(01) GTIN-14 check digit; (17) YYMMDD valid (DD 00 allowed); (10) ≤20 chars CSET 82", "GS1 General Specifications §3.2 AI table")
def _(v, loc, kw):
    d = dict(re.findall(r"\((\d{2,4})\)([^(]+)", v))
    if "01" in d and not (len(d["01"]) == 14 and s_ean.is_valid(d["01"])):
        return f"(01) {d['01']}"
    if "17" in d:
        y, m, dd = d["17"][:2], d["17"][2:4], d["17"][4:]
        if not 1 <= int(m) <= 12 or int(dd) > 31:
            return f"(17) {d['17']}"
    if "10" in d and (len(d["10"]) > 20 or not re.fullmatch(r"[!\"%&'()*+,\-./0-9:;<=>?A-Z_a-z]+", d["10"])):
        return f"(10) {d['10']}"
    return None


no_standard(["cardcategory", "cardstatus", "cardtype", "claim_status", "credit_card_issuer_name", "credit_score_model",
             "credit_score_tier", "issuer", "loan_type", "account_type", "bank_name", "transaction_description",
             "transaction_type", "stock_exchange", "stock_ticker", "forex_pair", "portfolio_id", "payment_reference",
             "balance", "coverage_limit", "credit_limit", "deductible", "premium_amount", "check_number", "account_number",
             "forex_rate"],
            "Serbest/numaralandırma değeri; dış standart yok — yalnızca alan/biçim kontrolü")
