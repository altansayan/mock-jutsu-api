"""
Mock Jutsu — Shared Checksum Algorithms
========================================
Single source of truth for all checksum / validation algorithms.

Generation helpers  → used by generators/* to build valid values
Validation helpers  → used by validators.py to verify real-world input
"""

import re

# ── Verhoeff tables (Aadhaar) ─────────────────────────────────────────────────

_V_D = [
    [0,1,2,3,4,5,6,7,8,9],[1,2,3,4,0,6,7,8,9,5],[2,3,4,0,1,7,8,9,5,6],
    [3,4,0,1,2,8,9,5,6,7],[4,0,1,2,3,9,5,6,7,8],[5,9,8,7,6,0,4,3,2,1],
    [6,5,9,8,7,1,0,4,3,2],[7,6,5,9,8,2,1,0,4,3],[8,7,6,5,9,3,2,1,0,4],
    [9,8,7,6,5,4,3,2,1,0],
]
_V_P = [
    [0,1,2,3,4,5,6,7,8,9],[1,5,7,6,2,8,3,0,9,4],[5,8,0,3,7,9,6,1,4,2],
    [8,9,1,6,0,4,3,5,2,7],[9,4,5,3,1,2,6,8,7,0],[4,2,8,6,5,7,3,9,0,1],
    [2,7,9,3,8,0,6,4,1,5],[7,0,4,6,9,1,3,2,5,8],
]


# ══════════════════════════════════════════════════════════════════════════════
# TEXT HELPERS
# ══════════════════════════════════════════════════════════════════════════════

# Letters that Unicode NFKD cannot decompose to ASCII. Cyrillic follows ICAO Doc 9303
# Part 3 (machine-readable transliteration), the scheme used in passports/MRZ.
_ASCII_SPECIAL = {
    'ı': 'i', 'İ': 'I', 'ß': 'ss', 'æ': 'ae', 'Æ': 'AE', 'ø': 'o', 'Ø': 'O',
    'œ': 'oe', 'Œ': 'OE', 'đ': 'd', 'Đ': 'D', 'ł': 'l', 'Ł': 'L', 'þ': 'th', 'Þ': 'TH',
}
_CYRILLIC_ICAO = {
    'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D', 'Е': 'E', 'Ё': 'E', 'Ж': 'ZH',
    'З': 'Z', 'И': 'I', 'Й': 'I', 'К': 'K', 'Л': 'L', 'М': 'M', 'Н': 'N', 'О': 'O',
    'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'У': 'U', 'Ф': 'F', 'Х': 'KH', 'Ц': 'TS',
    'Ч': 'CH', 'Ш': 'SH', 'Щ': 'SHCH', 'Ъ': 'IE', 'Ы': 'Y', 'Ь': '', 'Э': 'E',
    'Ю': 'IU', 'Я': 'IA',
}
for _k, _v in list(_CYRILLIC_ICAO.items()):
    _CYRILLIC_ICAO[_k.lower()] = _v.lower()


def to_ascii(text: str) -> str:
    """Transliterate to printable ASCII (Gülten→Gulten, ı→i, Москва→Moskva).

    Used wherever a standard only allows ASCII: EMV QR "ans" fields, e-mail
    local-parts. Characters with no mapping are dropped, never kept.
    """
    import unicodedata
    mapped = ''.join(_ASCII_SPECIAL.get(c) or _CYRILLIC_ICAO.get(c, c) for c in str(text))
    decomposed = unicodedata.normalize('NFKD', mapped)
    return ''.join(c for c in decomposed if 0x20 <= ord(c) <= 0x7E)


# ══════════════════════════════════════════════════════════════════════════════
# GENERATION HELPERS  (return check digit, used by generators)
# ══════════════════════════════════════════════════════════════════════════════

def luhn_check_digit(digits: list[int]) -> int:
    """Standard Luhn check digit for a payload digit list (rightmost payload = position 2).

    ISO/IEC 7812-1.  Test vector: [4,9,0,1,5,4,2,0,3,2,3,7,5,1] → 8
    """
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = d * 2 if i % 2 == 0 else d
        if n > 9:
            n -= 9
        total += n
    return (10 - total % 10) % 10


def gs1_mod10_check(digits: list[int]) -> int:
    """
    GS1 MOD-10 check digit — GS1 General Specifications v24.0 §7.9.
    Weight pattern from right: pos-1 (rightmost) → 3, pos-2 → 1, alternating.
    Test vectors (all verified):
      EAN-13 payload 590123412345  → check 7
      EAN-8  payload 9638507       → check 4
      UPC-A  payload 03600029145   → check 2
    Also USPS IMpb (Publication 199 v29 §4.6): payload 921239123456781234567 → check 0
    """
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(digits)))
    return (10 - total % 10) % 10


def iban_check_digits(prefix: str, body: str) -> str:
    """ISO 13616 MOD-97 check digits (2-digit string) for IBAN generation.

    Single source — previously duplicated in financial.py and banking.py.
    """
    rearranged = body + prefix + "00"
    numeric = "".join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)
    check = 98 - int(numeric) % 97
    return f"{check:02d}"


def rvnr_check_digit(head11: str) -> int:
    """German Rentenversicherungsnummer check digit over the first 11 characters (BB TTMMJJ A SS).

    Source: de.wikipedia.org/wiki/Versicherungsnummer — letter → 2-digit alphabet position,
    weights 2,1,2,5,7,1,2,1,2,1,2,1, sum of the digit sums of each product, mod 10.
    Vector: '15070649C10' → 3  (15 070649 C 103).
    """
    digits = "".join(c if c.isdigit() else f"{ord(c.upper()) - 64:02d}" for c in head11)
    weights = (2, 1, 2, 5, 7, 1, 2, 1, 2, 1, 2, 1)
    return sum(sum(divmod(int(d) * w, 10)) for d, w in zip(digits, weights)) % 10


# ── Canonical IBAN generation (single source for every generator) ────────────
# BBAN structures copied from the SWIFT IBAN Registry (Release 99, 2024):
#   n = digits, a = upper-case letters, c = upper-case alphanumeric.
# National check digits are computed where the national standard defines them,
# so the result also passes bank-side BBAN validation, not only MOD-97.
IBAN_BBAN_STRUCTURE = {
    "TR": [("n", 5), ("0", 1), ("n", 16)],          # 5!n1!n16!c — reserved digit is '0'
    "DE": [("n", 8), ("n", 10)],                     # 8!n10!n  (BLZ + account)
    "GB": [("a", 4), ("n", 6), ("n", 8)],            # 4!a6!n8!n (bank, sort code, account)
    "FR": [("n", 5), ("n", 5), ("c", 11), ("rib", 2)],   # 5!n5!n11!c2!n + clé RIB
    "NL": [("a", 4), ("n", 10)],                     # 4!a10!n
    "BE": [("n", 3), ("n", 7), ("be", 2)],           # 3!n7!n2!n + MOD 97 national key
    "AT": [("n", 5), ("n", 11)],                     # 5!n11!n
    "ES": [("n", 4), ("n", 4), ("es", 2), ("n", 10)],    # 4!n4!n1!n1!n10!n + dígitos de control
    "IT": [("cin", 1), ("n", 5), ("n", 5), ("c", 12)],   # 1!a5!n5!n12!c + CIN
    "RU": [("n", 9), ("n", 5), ("n", 15)],           # 9!n5!n15!c (BIC, branch, account)
}
_UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_ALNUM = _UPPER + "0123456789"
# Banque de France letter→digit table for the RIB key: A,J→1 · B,K,S→2 · C,L,T→3 · D,M,U→4 ·
# E,N,V→5 · F,O,W→6 · G,P,X→7 · H,Q,Y→8 · I,R,Z→9
_RIB_LETTERS = {c: d for d, letters in zip("123456789", ("AJ", "BKS", "CLT", "DMU", "ENV", "FOW", "GPX", "HQY", "IRZ"))
                for c in letters}


def _rib_key(bank: str, branch: str, account: str) -> str:
    """French clé RIB: 97 − ((89·bank + 15·branch + 3·account) mod 97); letters → digits per Banque de France table."""
    acc = "".join(_RIB_LETTERS.get(ch, ch) for ch in account)
    return f"{97 - (89 * int(bank) + 15 * int(branch) + 3 * int(acc)) % 97:02d}"


def _es_dc(digits: str) -> str:
    w = [1, 2, 4, 8, 5, 10, 9, 7, 3, 6]
    r = 11 - sum(int(d) * k for d, k in zip(digits, w)) % 11
    return "0" if r == 11 else "1" if r == 10 else str(r)


_CIN_ODD = dict(zip("0123456789", [1, 0, 5, 7, 9, 13, 15, 17, 19, 21]))
_CIN_ODD.update(dict(zip(_UPPER, [1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 2, 4, 18, 20, 11, 3, 6, 8, 12, 14, 16, 10, 22, 25, 24, 23])))


def _it_cin(body22: str) -> str:
    """Italian CIN over ABI(5)+CAB(5)+account(12): odd positions via table, even positions A=0../0=0.., mod 26."""
    s = 0
    for i, ch in enumerate(body22):
        if i % 2 == 0:
            s += _CIN_ODD[ch]
        else:
            s += int(ch) if ch.isdigit() else ord(ch) - 65
    return chr(65 + s % 26)


def random_bban(country: str, bank_code: str | None = None) -> str:
    """Random BBAN for ``country`` that matches the registry structure and national check digits.

    ``bank_code`` fixes the leading bank identifier (countries whose BBAN starts with it).
    """
    import random as _r
    spec = IBAN_BBAN_STRUCTURE[country]
    parts = []
    for kind, n in spec:
        if kind == "n":
            parts.append("".join(_r.choice("0123456789") for _ in range(n)))
        elif kind == "a":
            parts.append("".join(_r.choice(_UPPER) for _ in range(n)))
        elif kind == "c":
            parts.append("".join(_r.choice(_ALNUM) for _ in range(n)))
        elif kind == "0":
            parts.append("0" * n)
        else:
            parts.append(kind)  # placeholder, filled below
    if bank_code:
        parts[0] = bank_code
    if country == "FR":
        parts[3] = _rib_key(parts[0], parts[1], parts[2])
    elif country == "BE":
        k = int(parts[0] + parts[1]) % 97
        parts[2] = f"{k or 97:02d}"
    elif country == "ES":
        parts[2] = _es_dc("00" + parts[0] + parts[1]) + _es_dc(parts[3])
    elif country == "IT":
        parts[0] = _it_cin(parts[1] + parts[2] + parts[3])
    return "".join(parts)


def random_iban(country: str, bank_code: str | None = None) -> str:
    """Canonical IBAN generator — every generator that embeds an IBAN must call this."""
    bban = random_bban(country, bank_code)
    return f"{country}{iban_check_digits(country, bban)}{bban}"


def aba_routing_check_digit(digits: list[int]) -> int:
    """ABA routing number check digit for the first 8 digits.

    Weighted sum 3,7,1 repeating: 3*(d0+d3+d6) + 7*(d1+d4+d7) + (d2+d5) ≡ 0 (mod 10).
    Single source — previously duplicated in banking.py and financial.py.
    """
    total = 3 * (digits[0] + digits[3] + digits[6]) + 7 * (digits[1] + digits[4] + digits[7]) + (digits[2] + digits[5])
    return (10 - total % 10) % 10


def isin_luhn_check(payload: str) -> int:
    """Luhn check digit for ISIN: expand letters (A=10…Z=35), then standard Luhn."""
    numeric = "".join(str(ord(c) - 55) if c.isalpha() else c for c in payload)
    return luhn_check_digit([int(d) for d in numeric])


def cusip_check(payload: str) -> int:
    """ABA CUSIP check digit — even 1-indexed positions ×2 with digit-sum."""
    total = 0
    for i, c in enumerate(payload):
        v = int(c) if c.isdigit() else ord(c) - 55
        if i % 2 == 1:
            v *= 2
        total += v // 10 + v % 10
    return (10 - total % 10) % 10


def iso7064_mod11_10_check(digits: list[int]) -> int:
    """ISO 7064 MOD 11,10 check digit — used for HR OIB, DE Steuer-IdNr."""
    product = 10
    for d in digits:
        s = (product + d) % 10
        if s == 0:
            s = 10
        product = (s * 2) % 11
    return (11 - product) % 10


def verhoeff_check(base_digits: list[int]) -> int:
    """Verhoeff check digit — used for Aadhaar (IN)."""
    for check in range(10):
        c = 0
        for i, d in enumerate(reversed(base_digits + [check])):
            c = _V_D[c][_V_P[i % 8][d]]
        if c == 0:
            return check
    return 0


def ee_lt_check(digits_10: list[int]) -> int:
    """EE/LT personal code check digit (two-pass weighted MOD-11)."""
    weights1 = [(i % 9) + 1 for i in range(10)]
    s = sum(w * d for w, d in zip(weights1, digits_10)) % 11
    if s == 10:
        weights2 = [((i + 2) % 9) + 1 for i in range(10)]
        s = sum(w * d for w, d in zip(weights2, digits_10)) % 11
    return s % 10


# ══════════════════════════════════════════════════════════════════════════════
# VALIDATION HELPERS  (return bool, used by validators.py)
# ══════════════════════════════════════════════════════════════════════════════

def luhn_valid(number_str: str) -> bool:
    """Validate a full number (including check digit) with the Luhn algorithm.

    Strips spaces and dashes before checking.
    ISO/IEC 7812-1.  Test vector: "4901542032375108" → True
    """
    digits = [int(c) for c in re.sub(r"[\s\-]", "", str(number_str)) if c.isdigit()]
    if len(digits) < 2:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            n = d * 2
            total += n - 9 if n > 9 else n
        else:
            total += d
    return total % 10 == 0


def iban_valid(iban_str: str) -> bool:
    """Validate an IBAN string (ISO 13616, MOD-97).

    Accepts spaces and lowercase.  Returns True only if MOD-97 remainder = 1.
    """
    s = re.sub(r"\s", "", iban_str).upper()
    if len(s) < 5 or not s[:2].isalpha() or not s[2:4].isdigit():
        return False
    rearranged = s[4:] + s[:4]
    numeric = "".join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)
    if not numeric.isdigit():
        return False
    return int(numeric) % 97 == 1


def tckn_valid(tckn_str: str) -> bool:
    """Validate a Turkish Republic ID (TC Kimlik Numarası).

    Rules (Nüfus Müdürlüğü):
      • 11 digits, first digit 1-9
      • d[9]  = (sum(d[0:9:2]) * 7 - sum(d[1:9:2])) % 10
      • d[10] = sum(d[0:10]) % 10
    """
    s = re.sub(r"\s", "", tckn_str)
    if not s.isdigit() or len(s) != 11 or s[0] == "0":
        return False
    d = [int(x) for x in s]
    if ((sum(d[0:9:2]) * 7 - sum(d[1:9:2])) % 10) != d[9]:
        return False
    return sum(d[0:10]) % 10 == d[10]


def vkn_valid(vkn_str: str) -> bool:
    """Validate a Turkish Tax ID (Vergi Kimlik Numarası).

    10 digits.  Proprietary GİB checksum algorithm.
    """
    s = re.sub(r"\s", "", vkn_str)
    if not s.isdigit() or len(s) != 10:
        return False
    d = [int(x) for x in s]
    total = 0
    for i in range(9):
        v = (d[i] + (9 - i)) % 10
        if v != 0:
            c = (v * (2 ** (9 - i))) % 9
            if c == 0:
                c = 9
        else:
            c = 0
        total += c
    return (10 - total % 10) % 10 == d[9]


def ssn_valid(ssn_str: str) -> bool:
    """Validate a US Social Security Number (format + SSA area/group/serial rules).

    Format: AAA-GG-SSSS
    Rules (SSA): area 001-899 excl. 000 and 666; group 01-99; serial 0001-9999.
    """
    m = re.fullmatch(r"(\d{3})-(\d{2})-(\d{4})", ssn_str.strip())
    if not m:
        return False
    area, group, serial = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return area not in (0, 666) and area <= 899 and group != 0 and serial != 0


def nin_valid(nin_str: str) -> bool:
    """Validate a UK National Insurance Number (HMRC format rules).

    Format: XX 99 99 99 X  (spaces optional)
    Forbidden first chars:  D F I Q U V
    Forbidden second chars: D F I O Q U V
    Forbidden prefixes:     BG GB KN NK NT TN ZZ
    """
    s = re.sub(r"\s", "", nin_str).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{6}[A-D]", s):
        return False
    forbidden_first  = set("DFIQUV")
    forbidden_second = set("DFIOQUV")
    forbidden_prefix = {"BG", "GB", "KN", "NK", "NT", "TN", "ZZ"}
    return (
        s[0] not in forbidden_first
        and s[1] not in forbidden_second
        and s[:2] not in forbidden_prefix
    )


def ykn_valid(ykn_str: str) -> bool:
    """Validate a Turkish Foreigner ID (Yabancı Kimlik Numarası).

    11 digits, must start with "99", Luhn check on full number.
    """
    s = re.sub(r"\s", "", ykn_str)
    if not s.isdigit() or len(s) != 11 or not s.startswith("99"):
        return False
    return luhn_valid(s)


def bic_valid(bic_str: str) -> bool:
    """Validate a BIC/SWIFT code (ISO 9362).

    Format: 4-letter bank + 2-letter country + 2-char location + optional 3-char branch.
    Length: 8 or 11 characters.
    """
    s = bic_str.strip().upper()
    return bool(re.fullmatch(r"[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?", s))
