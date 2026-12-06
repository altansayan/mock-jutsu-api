"""
Spec-oracle tests — added after the 2026-12 audit.

Rule for this file: every expected value / range / list below is copied from a
published standard (source cited next to it). Nothing is imported from the
generators' own tables. A test that reads the generator's table to decide what
is "correct" is circular and is not allowed here.
"""
import csv
import io
import json
import re

import pytest

from mockjutsu.core import MockJutsuCore
from mockjutsu.errors import InvalidParameterError, MockJutsuError

jutsu = MockJutsuCore()


def _luhn_ok(s: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(s)):
        d = int(ch)
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


# ── Payment card IIN ranges ──────────────────────────────────────────────────
# Source: ISO/IEC 7812 IIN registry as summarised in
# https://en.wikipedia.org/wiki/Payment_card_number (IIN ranges table).
# (low, high, prefix_length) ; lengths = allowed PAN lengths
_CARD_SPEC = {
    'visa':       {'ranges': [(4, 4, 1)],                                  'lengths': {13, 16, 19}},
    'mastercard': {'ranges': [(51, 55, 2), (2221, 2720, 4)],               'lengths': {16}},
    'amex':       {'ranges': [(34, 34, 2), (37, 37, 2)],                   'lengths': {15}},
    'diners':     {'ranges': [(30, 30, 2), (36, 36, 2), (38, 39, 2)],      'lengths': set(range(14, 20))},
    'discover':   {'ranges': [(6011, 6011, 4), (644, 649, 3), (65, 65, 2)], 'lengths': set(range(16, 20))},
    'jcb':        {'ranges': [(3528, 3589, 4)],                            'lengths': set(range(16, 20))},
    'unionpay':   {'ranges': [(62, 62, 2)],                                'lengths': set(range(16, 20))},
    'maestro':    {'ranges': [(5018, 5018, 4), (5020, 5020, 4), (5038, 5038, 4), (5893, 5893, 4),
                              (6304, 6304, 4), (6759, 6759, 4), (6761, 6763, 4)], 'lengths': set(range(12, 20))},
    'mir':        {'ranges': [(2200, 2204, 4)],                            'lengths': set(range(16, 20))},
    'troy':       {'ranges': [(9792, 9792, 4)],                            'lengths': {16}},
    'rupay':      {'ranges': [(60, 60, 2), (65, 65, 2), (81, 82, 2), (508, 508, 3)], 'lengths': {16}},
}
_CARD_ALIASES = {
    'mc': 'mastercard', 'master card': 'mastercard', 'MasterCard': 'mastercard',
    'american express': 'amex', 'AmericanExpress': 'amex',
    'diners club': 'diners', 'dinersclub': 'diners',
    'union pay': 'unionpay', 'china unionpay': 'unionpay',
    'VISA': 'visa', ' visa ': 'visa',
}


def _matched_ranges(pan: str, net: str):
    return [r for r in _CARD_SPEC[net]['ranges'] if r[0] <= int(pan[:r[2]]) <= r[1]]


@pytest.mark.parametrize('network', sorted(_CARD_SPEC))
def test_card_number_in_spec_range(network):
    seen = set()
    for _ in range(3000):
        pan = jutsu.generate('cardnum', network=network)
        assert pan.isdigit(), pan
        assert len(pan) in _CARD_SPEC[network]['lengths'], f'{network} length {len(pan)}: {pan}'
        assert _luhn_ok(pan), f'{network} Luhn: {pan}'
        hit = _matched_ranges(pan, network)
        assert hit, f'{network}: {pan} outside published IIN ranges'
        seen.update(hit)
    # every published range must actually be produced (catches "missing 2-series")
    assert seen == set(_CARD_SPEC[network]['ranges']), f'{network}: ranges never produced: {set(_CARD_SPEC[network]["ranges"]) - seen}'


@pytest.mark.parametrize('alias,canonical', sorted(_CARD_ALIASES.items()))
def test_card_network_aliases(alias, canonical):
    for _ in range(200):
        pan = jutsu.generate('cardnum', network=alias)
        assert _matched_ranges(pan, canonical), f'alias {alias!r} → {pan} is not {canonical}'


@pytest.mark.parametrize('bad', ['xyz', 'visaa', 'master', ''])
def test_card_unknown_network_raises(bad):
    with pytest.raises(InvalidParameterError):
        jutsu.generate('cardnum', network=bad)


# ── NPI ──────────────────────────────────────────────────────────────────────
# Source: CMS NPI standard (45 CFR 162.406) — 10 digits, first digit 1 or 2,
# check digit = Luhn over '80840' + first 9 digits.
# Secondary refs: https://stedi.com/docs/healthcare/national-provider-identifier
def test_npi_spec():
    for _ in range(3000):
        v = jutsu.generate('npi')
        assert re.fullmatch(r'[12]\d{9}', v), f'NPI must start with 1 or 2: {v}'
        assert _luhn_ok('80840' + v), f'NPI check digit: {v}'


def test_npi_known_vector():
    assert _luhn_ok('80840' + '1234567893')   # Stedi worked example


# ── ISBN-13 ──────────────────────────────────────────────────────────────────
# Source: International ISBN Agency range message — 979-0 is ISMN (music), not ISBN.
# Registration groups assigned under 979: 8, 10, 11, 12.
def test_isbn13_never_ismn_and_valid_979_groups():
    for _ in range(3000):
        v = jutsu.generate('isbn13')
        assert not v.startswith('9790'), f'979-0 is ISMN, not ISBN: {v}'
        if v.startswith('979'):
            assert v[3] == '8' or v[3:5] in ('10', '11', '12'), f'unassigned 979 group: {v}'


def test_isbn13_registration_group_exists_stdnum():
    isbn = pytest.importorskip('stdnum.isbn')
    for _ in range(1000):
        v = jutsu.generate('isbn13')
        isbn.split(v)   # raises if registration group / publisher range is invalid


# ── USPS IMpb ────────────────────────────────────────────────────────────────
# Source: USPS Publication 199 v29 (2024) §4.6. Positions counted from the right,
# check digit = position 1; even positions ×3, odd positions (≥3) ×1, mod 10.
def _usps_check(payload: str) -> int:
    rev = payload[::-1]                        # rev[0] = matrix position 2
    even = sum(int(d) for d in rev[0::2])
    odd = sum(int(d) for d in rev[1::2])
    return (10 - (even * 3 + odd) % 10) % 10


def test_usps_oracle_against_pub199_example():
    assert _usps_check('921239123456781234567') == 0   # Pub 199 §4.6 worked example → 0


def test_usps_tracking_check_digit():
    for _ in range(2000):
        v = jutsu.generate('tracking_number', carrier='usps')
        assert re.fullmatch(r'\d{22}', v), v
        assert _usps_check(v[:-1]) == int(v[-1]), f'USPS Pub 199 check digit: {v}'


# ── EMV QR (EMVCo Merchant-Presented Mode v1.1) ──────────────────────────────
# Root data objects are "ans" (ASCII 0x20–0x7E); Merchant Name (59) ≤ 25,
# Merchant City (60) ≤ 15. Length field counts characters of that ASCII value.
def _parse_tlv(s: str) -> dict:
    out, i = {}, 0
    while i < len(s):
        tag, ln = s[i:i + 2], int(s[i + 2:i + 4])
        out[tag] = s[i + 4:i + 4 + ln]
        i += 4 + ln
    return out


@pytest.mark.parametrize('qr_type', ['emv_qr_p2p', 'emv_qr_pos', 'emv_qr_atm'])
@pytest.mark.parametrize('locale', ['TR', 'US', 'UK', 'DE', 'FR', 'RU'])
def test_emv_qr_ascii_and_lengths(qr_type, locale):
    for _ in range(300):
        v = jutsu.generate(qr_type, locale=locale)
        assert all(0x20 <= ord(c) <= 0x7E for c in v), f'non-ASCII in EMV QR: {v!r}'
        t = _parse_tlv(v)
        assert set(t) >= {'00', '58', '59', '63'}, t
        assert 1 <= len(t['59']) <= 25, f'merchant name length: {t["59"]!r}'
        if '60' in t:
            assert 1 <= len(t['60']) <= 15, f'merchant city length: {t["60"]!r}'


# ── CSV export (RFC 4180) ────────────────────────────────────────────────────
def test_export_csv_roundtrips_rfc4180():
    records = [
        {'a': 'plain', 'b': 'has,comma', 'c': 'has "quote"'},
        {'a': 'line1\nline2', 'b': '', 'c': 'İstanbul, Şişli'},
    ]
    out = jutsu.export({}, format='csv', records=records)
    parsed = list(csv.DictReader(io.StringIO(out)))
    assert parsed == records


# ── Profile e-mail (RFC 5321 local-part should be ASCII for compatibility) ───
def test_profile_email_ascii_tr():
    for _ in range(1500):
        p = jutsu.profile(locale='TR')
        email = p['email'] if isinstance(p, dict) else json.loads(p)['email']
        assert email.isascii(), f'non-ASCII e-mail: {email}'
        assert re.fullmatch(r'[a-z0-9._-]+@[a-z0-9.-]+\.[a-z]{2,}', email), email


# ── age bounds ───────────────────────────────────────────────────────────────
def test_age_equal_bounds_is_exact():
    assert {jutsu.generate('age', min=30, max=30) for _ in range(200)} == {30}


def test_age_inclusive_bounds():
    vals = {jutsu.generate('age', min=18, max=20) for _ in range(500)}
    assert vals == {18, 19, 20}


def test_age_reversed_bounds_raise():
    with pytest.raises(InvalidParameterError):
        jutsu.generate('age', min=80, max=18)


def test_errors_are_valueerrors():
    assert issubclass(MockJutsuError, ValueError)
    assert issubclass(InvalidParameterError, MockJutsuError)
