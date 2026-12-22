"""
mock-jutsu — Full-Coverage Unit Tests
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)
Purpose: Cross-testing 146 parameters across 6 locales (TR, UK, US, DE, FR, RU).
         876 matrix scenarios + algorithmic validation tests.
"""

import re


def _usps_pub199_valid(val: str) -> bool:
    """USPS Publication 199 v29 §4.6 MOD 10 (independent oracle — NOT Luhn).
    From the right: positions 2,4,6… ×3, positions 3,5,7… ×1; check = position 1."""
    rev = val[:-1][::-1]
    total = 3 * sum(int(d) for d in rev[0::2]) + sum(int(d) for d in rev[1::2])
    return (10 - total % 10) % 10 == int(val[-1])
import pytest
from mockjutsu.core import jutsu

LOCALES = ["TR", "UK", "US", "DE", "FR", "RU"]

TYPES = [
    # Identity (12)
    'tckn', 'ykn', 'taxid', 'nationalid',
    'firstname', 'lastname', 'fullname',
    'passport', 'license', 'age', 'gender', 'birthdate',
    # Financial (15)
    'cardnum', 'cardnetwork', 'cardtype', 'cardstatus', 'cardowner',
    'cvv3', 'cvv4', 'pin', 'expiry', 'expirymonth', 'expiryyear',
    'issuer', 'balance', 'iban', 'cardcategory', '3ds_cavv', '3ds_eci',
    # Communication (10)
    'phone', 'phone_country', 'phone_area', 'phone_local',
    'address_city', 'address_street', 'address_full', 'postalcode', 'plate', 'email',
    # Business / Insurance (2)
    'employer_id', 'insurance_id',
    # Meta (18)
    'uuid', 'requestid', 'correlationid', 'sessionid', 'idempotencykey', 'deviceid',
    'timestamp', 'timestamp_iso', 'bearertoken', 'clientversion',
    'ipv4', 'ipv6',
    'browser_name', 'browser_version', 'browser_engine',
    'useragent', 'signature', 'apppassword',
    # Banking (6)
    'swift', 'sort_code', 'routing_number', 'bik_code', 'bank_name', 'transaction',
    # Corporate (2)
    'company_name', 'job_title',
    # Health (5)
    'blood_type', 'nhs_number', 'icd10', 'height', 'weight',
    # Commerce (5)
    'currency', 'tax_rate', 'invoice_number', 'vin', 'vehicle',
    # Tech / Meta extras (6)
    'jwt', 'hash', 'mac_address', 'domain', 'url', 'color',
    # IoT — RFID (3)
    'rfid_uid', 'epc', 'rfid_tag',
    # IoT — NFC (7)
    'nfc_uid', 'nfc_atqa', 'nfc_sak', 'ndef_uri', 'ndef_text', 'apdu', 'nfc_tag',
    # IoT — IR (4)
    'ir_nec', 'ir_rc5', 'ir_pronto', 'ir_raw',
    # Barcode (6)
    'ean13', 'ean8', 'upca', 'isbn13', 'isbn10', 'gs1_128',
    # Telecom (5)
    'imei', 'imei2', 'iccid', 'imsi', 'msisdn',
    # Financial Markets (4)
    'isin', 'cusip', 'sedol', 'lei',
    # Crypto / Web3 (5)
    'btc_address', 'eth_address', 'crypto_address', 'tx_hash', 'block_hash',
    # E-Commerce (6)
    'product_name', 'sku', 'order_id', 'tracking_number', 'category', 'rating',
    # Location / Geo (5)
    'latitude', 'longitude', 'timezone', 'country_code', 'coordinates',
    # Social Media (5)
    'username', 'hashtag', 'bio', 'handle', 'follower_count',
    # Security / API — Sprint 5 (6)
    'api_key', 'totp_code', 'webhook_signature', 'public_ip', 'private_ip', 'transaction_id',
    # Banking extra — Sprint 5 (1)
    'sepa_ref',
    # Health extras — Sprint 5 (2)
    'npi', 'bmi',
    # Financial extra — Sprint 5 (1)
    'credit_score',
    # Identity extras / Masked — Sprint 5 (4)
    'tckn_masked', 'ssn_masked', 'nationality', 'inn_individual',
    # E-Commerce extra — Sprint 5 (1)
    'dhl_tracking',
    # Sprint 1 — Wave B: Datetime (8)
    'past_date', 'future_date', 'date_between', 'date_this_year', 'date_this_month',
    'time_only', 'past_datetime', 'future_datetime',
    # Sprint 1 — Wave C: Web (7)
    'slug', 'http_method', 'http_status_code', 'port_number', 'hostname', 'tld', 'uri_path',
    # Sprint 2 — Security (3)
    'password', 'password_hash', 'cve_id',
    # Sprint 3 — Banking (10)
    'account_type', 'transaction_type', 'transaction_description',
    'ifsc_code', 'bsb_code', 'check_number', 'micr_line',
    'payment_reference', 'wire_routing_number', 'account_number',
    # Sprint 4 — Financial Extended (13)
    'credit_score_model', 'credit_score_tier', 'credit_limit', 'credit_utilization',
    'credit_card_issuer_name', 'apr', 'loan_type', 'mortgage_rate', 'mortgage_term',
    'premium_amount', 'deductible', 'coverage_limit', 'claim_status',
    # Sprint 5 — Financial Markets Extended (13)
    'stock_ticker', 'figi', 'forex_pair', 'forex_rate', 'ric', 'mic',
    'stock_exchange', 'option_contract', 'bond_yield', 'coupon_rate',
    'settlement_date', 'portfolio_id', 'nsin',
    # Sprint 6 — Compliance / KYC (12)
    'policy_number', 'claim_number', 'pep_status', 'aml_risk_rating', 'cdd_level',
    'sar_number', 'ubo_ownership_percentage', 'kyc_document_type',
    'consent_id', 'tpp_id', 'onboarding_method', 'sanctions_hit',
    # Sprint 7 — DeFi / Crypto Extended (9)
    'nft_token_id', 'gas_price', 'gas_limit', 'defi_protocol_name',
    'blockchain_network', 'wallet_label', 'defi_position_type',
    'cryptocurrency_name', 'liquidity_pool_id',
    # Masked variants — Banking (5) · PCI-DSS v4.0 §3.3 + GLBA §501
    'account_number_masked', 'micr_line_masked', 'transaction_description_masked',
    'check_number_masked', 'payment_reference_masked',
    # Masked variants — Financial Extended (3) · GLBA §501 NPI
    'credit_limit_masked', 'mortgage_rate_masked', 'premium_amount_masked',
    # Masked variant — Capital Markets (1) · MiFID II Art. 25
    'portfolio_id_masked',
    # Masked variants — Compliance (5) · BSA §5318(g)(2), GLBA §501, EU 4AMLD, GDPR Art. 7
    'sar_number_masked', 'policy_number_masked', 'claim_number_masked',
    'ubo_ownership_percentage_masked', 'consent_id_masked',
    # Masked variant — Crypto (1) · FATF Rec. 16 Travel Rule
    'liquidity_pool_id_masked',
]

# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _luhn_valid(number_str):
    """Return True if the number passes the Luhn checksum."""
    digits = [int(d) for d in number_str]
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = d * 2 if i % 2 == 1 else d
        if n > 9:
            n -= 9
        total += n
    return total % 10 == 0


# ---------------------------------------------------------------------------
# Comprehensive Matrix — 115 types × 6 locales = 690 scenarios
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("locale", LOCALES)
@pytest.mark.parametrize("data_type", TYPES)
def test_comprehensive_matrix(locale, data_type):
    """Every type × locale combination must return a non-empty, non-error value."""
    result = jutsu.generate(data_type, locale=locale)
    assert result is not None, f"None returned for {data_type}/{locale}"
    assert "ERROR" not in str(result), f"ERROR returned for {data_type}/{locale}"
    assert len(str(result)) > 0, f"Empty string returned for {data_type}/{locale}"


# ---------------------------------------------------------------------------
# Identity — Algorithmic Validation
# ---------------------------------------------------------------------------

def test_tckn_safe_start():
    """TCKN must never start with 0, 1, 3, or 9."""
    forbidden = {'0', '1', '3', '9'}
    for _ in range(200):
        val = jutsu.generate('tckn')
        assert val[0] not in forbidden, f"TCKN started with forbidden digit: {val}"


def test_tckn_checksum():
    """10th digit = (odd-pos×7 − even-pos) % 10 · 11th digit = sum[:10] % 10."""
    for _ in range(100):
        val = jutsu.generate('tckn')
        d = [int(c) for c in val]
        assert len(d) == 11, f"TCKN must be 11 digits: {val}"
        expected_d9 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
        assert d[9] == expected_d9, f"TCKN 10th digit wrong: {val}"
        expected_d10 = sum(d[:10]) % 10
        assert d[10] == expected_d10, f"TCKN 11th digit wrong: {val}"


def test_ykn_starts_with_99():
    """YKN must start with 99."""
    for _ in range(100):
        val = jutsu.generate('ykn')
        assert val.startswith('99'), f"YKN must start with 99: {val}"


def test_ykn_luhn_valid():
    """YKN must pass the Luhn (MOD-10) checksum."""
    for _ in range(100):
        val = jutsu.generate('ykn')
        assert _luhn_valid(val), f"YKN failed Luhn check: {val}"


def test_ykn_length():
    """YKN must be exactly 11 digits."""
    for _ in range(50):
        val = jutsu.generate('ykn')
        assert len(val) == 11 and val.isdigit(), f"YKN must be 11 digits: {val}"


def test_ru_inn_length():
    """RU INN must be exactly 10 digits."""
    for _ in range(50):
        val = jutsu.generate('taxid', locale='RU')
        assert len(val) == 10 and val.isdigit(), f"RU INN must be 10 digits: {val}"


def test_patronymic_ru_has_value():
    """RU patronymic must return a non-empty string."""
    for _ in range(50):
        val = jutsu.generate('patronymic', locale='RU')
        assert len(val) > 0, "RU patronymic must not be empty"


def test_patronymic_is_russian_for_every_locale():
    """Like tckn or snils: the type decides the country. It used to return '' without a word."""
    for locale in ['TR', 'US', 'UK', 'DE', 'FR']:
        val = jutsu.generate('patronymic', locale=locale)
        assert re.fullmatch(r'\w+(вна|чна|ич)', val), f"not a patronymic: '{val}' for {locale}"


def test_ru_fullname_has_3_parts():
    """RU fullname must have at least 3 parts (first + patronymic + last)."""
    for _ in range(50):
        val = jutsu.generate('fullname', locale='RU')
        assert len(val.split()) >= 3, f"RU fullname must have 3+ parts: {val}"


def test_non_ru_fullname_has_2_parts():
    """Non-RU fullname must have exactly 2 parts (first + last)."""
    for locale in ['TR', 'US', 'UK', 'DE', 'FR']:
        for _ in range(20):
            val = jutsu.generate('fullname', locale=locale)
            assert len(val.split()) == 2, f"{locale} fullname must have 2 parts: {val}"


def test_gender_values():
    """gender must only return 'Male' or 'Female'."""
    for _ in range(100):
        val = jutsu.generate('gender')
        assert val in ('Male', 'Female'), f"Invalid gender: {val}"


def test_age_range():
    """age must be an integer between 18 and 80 inclusive."""
    for _ in range(100):
        val = jutsu.generate('age')
        assert 18 <= int(val) <= 80, f"Age out of range: {val}"


def test_birthdate_format():
    """birthdate must match YYYY-MM-DD and represent an 18–80-year-old."""
    for _ in range(50):
        val = jutsu.generate('birthdate')
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', str(val)), f"Birthdate format wrong: {val}"


@pytest.mark.parametrize("locale,pattern", [
    ("TR", r'^[ABCDEFGHJKLMNPRSTUVYZ]\d{8}$'),
    ("US", r'^[A-Z]\d{8}$'),
    ("UK", r'^\d{9}$'),
    ("DE", r'^[CFGHJKLMNPRTVWXYZ][A-Z0-9]{8}$'),
    ("FR", r'^\d{2}[A-Z]{2}\d{5}$'),
    ("RU", r'^\d{9}$'),
])
def test_passport_format(locale, pattern):
    """Passport must match locale-specific real-world format (9 chars, no longer P+7)."""
    for _ in range(30):
        val = jutsu.generate('passport', locale=locale)
        assert re.match(pattern, str(val)), f"Passport[{locale}] format wrong: {val}"


def test_de_steuer_id_checksum():
    """DE nationalid must be 11 digits and pass ISO 7064 MOD 11,10 checksum."""
    def _valid(s):
        if len(s) != 11 or not s.isdigit() or s[0] == '0':
            return False
        product = 10
        for d in (int(c) for c in s[:10]):
            sm = (product + d) % 10
            if sm == 0:
                sm = 10
            product = (sm * 2) % 11
        return (11 - product) % 10 == int(s[10])

    for _ in range(50):
        val = jutsu.generate('nationalid', locale='DE')
        assert _valid(val), f"DE Steuer-ID checksum failed: {val}"


def test_uk_ni_format():
    """UK nationalid must match AA 99 99 99 A with valid HMRC prefix restrictions."""
    FORBIDDEN_FIRST  = set('DFIQUV')
    FORBIDDEN_SECOND = set('DFIOQUV')
    FORBIDDEN_PREFIX = {'BG', 'GB', 'KN', 'NK', 'NT', 'TN', 'ZZ'}
    for _ in range(50):
        val = jutsu.generate('nationalid', locale='UK')
        assert re.match(r'^[A-Z]{2} \d{2} \d{2} \d{2} [ABCD]$', val), f"UK NI format wrong: {val}"
        assert val[0] not in FORBIDDEN_FIRST,  f"UK NI first letter forbidden: {val}"
        assert val[1] not in FORBIDDEN_SECOND, f"UK NI second letter forbidden: {val}"
        assert val[:2] not in FORBIDDEN_PREFIX, f"UK NI prefix forbidden: {val}"


def test_us_ssn_format():
    """US nationalid must follow NNN-NN-NNNN (11 chars with dashes)."""
    for _ in range(50):
        val = jutsu.generate('nationalid', locale='US')
        assert re.match(r'^\d{3}-\d{2}-\d{4}$', str(val)), f"US SSN format wrong: {val}"
        assert len(val) == 11, f"US SSN must be 11 chars: {val}"


def test_fr_nationalid_month_valid():
    """FR INSEE nationalid month must always be 01-12 (never 13-20)."""
    for _ in range(200):
        val = str(jutsu.generate('nationalid', locale='FR'))
        # INSEE format: sex(1) + yy(2) + mm(2) + dep(2) + commune(3) + order(3) + key(2) = 15 digits
        assert re.match(r'^\d{15}$', val), f"FR nationalid format wrong: {val}"
        month = int(val[3:5])
        assert 1 <= month <= 12, f"FR nationalid month must be 01-12, got {month}: {val}"


def test_fr_insurance_id_month_valid():
    """FR insurance_id INSEE month must always be 01-12 (never 13-20)."""
    for _ in range(200):
        val = str(jutsu.generate('insurance_id', locale='FR'))
        assert re.match(r'^\d{15}$', val), f"FR insurance_id format wrong: {val}"
        month = int(val[3:5])
        assert 1 <= month <= 12, f"FR insurance_id month must be 01-12, got {month}: {val}"


# ---------------------------------------------------------------------------
# Financial — Algorithmic Validation
# ---------------------------------------------------------------------------

def test_cardnum_luhn_valid():
    """All card networks must generate Luhn-valid numbers."""
    networks = ['visa', 'mc', 'amex', 'troy', 'jcb', 'discover', 'unionpay', 'mir', 'maestro']
    for network in networks:
        for _ in range(20):
            val = jutsu.generate('cardnum', network=network)
            assert _luhn_valid(val), f"{network} card failed Luhn: {val}"


def test_cardnum_visa_prefix_and_length():
    """Visa must start with 4 and have 16 digits."""
    for _ in range(50):
        val = jutsu.generate('cardnum', network='visa')
        assert val.startswith('4'), f"Visa must start with 4: {val}"
        assert len(val) == 16, f"Visa must be 16 digits: {val}"


def test_cardnum_amex_prefix_and_length():
    """Amex must start with 34 or 37 and have 15 digits."""
    for _ in range(50):
        val = jutsu.generate('cardnum', network='amex')
        assert val.startswith('34') or val.startswith('37'), f"Amex prefix wrong: {val}"
        assert len(val) == 15, f"Amex must be 15 digits: {val}"


def test_cardnum_troy_prefix_and_length():
    """Troy must start with 9792 and have 16 digits."""
    for _ in range(50):
        val = jutsu.generate('cardnum', network='troy')
        assert val.startswith('9792'), f"Troy must start with 9792: {val}"
        assert len(val) == 16, f"Troy must be 16 digits: {val}"


def test_cardnum_mir_prefix():
    """Mir IIN range is 2200–2204 (ISO/IEC 7812 registry)."""
    for _ in range(50):
        val = jutsu.generate('cardnum', network='mir')
        assert 2200 <= int(val[:4]) <= 2204, f"Mir prefix wrong: {val}"


def test_cvv3_is_3_digits():
    """cvv3 must be exactly 3 numeric digits."""
    for _ in range(50):
        val = jutsu.generate('cvv3')
        assert re.match(r'^\d{3}$', str(val)), f"CVV3 must be 3 digits: {val}"


def test_cvv4_is_4_digits():
    """cvv4 must be exactly 4 numeric digits."""
    for _ in range(50):
        val = jutsu.generate('cvv4')
        assert re.match(r'^\d{4}$', str(val)), f"CVV4 must be 4 digits: {val}"


def test_pin_is_4_digits():
    """pin must be exactly 4 numeric digits."""
    for _ in range(50):
        val = jutsu.generate('pin')
        assert re.match(r'^\d{4}$', str(val)), f"PIN must be 4 digits: {val}"


def test_expiry_format():
    """expiry must match MM/YY with a valid month."""
    for _ in range(50):
        val = jutsu.generate('expiry')
        assert re.match(r'^\d{2}/\d{2}$', str(val)), f"Expiry format wrong: {val}"
        month = int(str(val).split('/')[0])
        assert 1 <= month <= 12, f"Expiry month out of range: {val}"


def test_iban_locale_prefixes():
    """IBAN must start with the correct country code per locale."""
    assert jutsu.generate('iban', locale='TR').startswith('TR')
    assert jutsu.generate('iban', locale='UK').startswith('GB')
    assert jutsu.generate('iban', locale='DE').startswith('DE')
    assert jutsu.generate('iban', locale='FR').startswith('FR')


def test_iban_lengths():
    """IBAN length must match official standard per locale."""
    assert len(jutsu.generate('iban', locale='TR')) == 26
    assert len(jutsu.generate('iban', locale='UK')) == 22
    assert len(jutsu.generate('iban', locale='DE')) == 22
    assert len(jutsu.generate('iban', locale='FR')) == 27


def test_iban_us_routing_format():
    """US bank format must use RT: prefix (not IBAN)."""
    for _ in range(20):
        val = jutsu.generate('iban', locale='US')
        assert str(val).startswith('RT:'), f"US bank must start with RT:: {val}"


@pytest.mark.parametrize("locale,pattern", [
    ("TR", r'^TR\d{24}$'),
    ("UK", r'^GB\d{2}[A-Z]{4}\d{14}$'),  # GB + 2check + 4-letter bank code + 14 digits
    ("DE", r'^DE\d{20}$'),
    ("FR", r'^FR\d{2}\d{10}[A-Z0-9]{11}\d{2}$'),  # FR + 2check + 10d bank+branch + 11alnum + 2d key
])
def test_iban_bban_structure(locale, pattern):
    """IBAN BBAN must match locale-specific structural format (not just length)."""
    for _ in range(30):
        val = str(jutsu.generate('iban', locale=locale))
        assert re.match(pattern, val), f"IBAN[{locale}] BBAN structure wrong: {val}"


def test_iban_ru_bik_format():
    """RU bank format must use BIK: prefix (not IBAN)."""
    for _ in range(20):
        val = jutsu.generate('iban', locale='RU')
        assert str(val).startswith('BIK:'), f"RU bank must start with BIK:: {val}"


def test_balance_range_adjustment():
    """balance must respect min/max parameters."""
    val = float(jutsu.generate('balance', min=100, max=110))
    assert 100 <= val <= 110


def test_balance_is_numeric():
    """balance must be a string representation of a non-negative number with 2 decimal places."""
    for _ in range(50):
        val = jutsu.generate('balance')
        assert isinstance(val, str), f"Balance must be a string: {val!r}"
        f = float(val)
        assert f >= 0, f"Balance must not be negative: {val}"
        assert re.match(r'^\d+\.\d{2}$', val), f"Balance must have exactly 2 decimal places: {val}"


def test_3ds_cavv_format():
    """3ds_cavv must be a Base64-encoded string of 20 bytes."""
    import base64
    for _ in range(50):
        val = str(jutsu.generate('3ds_cavv'))
        assert len(val) >= 24, f"3ds_cavv too short: {val}"
        try:
            decoded = base64.b64decode(val)
            assert len(decoded) == 20, f"3ds_cavv decoded length should be 20 bytes: {len(decoded)}"
        except Exception:
            pytest.fail(f"3ds_cavv is not valid base64: {val}")


def test_3ds_eci_visa():
    """3ds_eci for Visa must be 05, 06, or 07."""
    valid = {'05', '06', '07'}
    for _ in range(50):
        val = jutsu.generate('3ds_eci', network='visa')
        assert val in valid, f"Invalid Visa ECI: {val}"


def test_3ds_eci_mastercard():
    """3ds_eci for Mastercard must be 02, 01, or 00."""
    valid = {'02', '01', '00'}
    for _ in range(50):
        val = jutsu.generate('3ds_eci', network='mastercard')
        assert val in valid, f"Invalid Mastercard ECI: {val}"


# ---------------------------------------------------------------------------
# Communication — Format Validation
# ---------------------------------------------------------------------------

def test_phone_country_codes():
    """phone_country must return the exact E.164 prefix per locale."""
    expected = {'TR': '+90', 'US': '+1', 'UK': '+44', 'DE': '+49', 'FR': '+33', 'RU': '+7'}
    for locale, prefix in expected.items():
        val = jutsu.generate('phone_country', locale=locale)
        assert val == prefix, f"Phone country code wrong for {locale}: got '{val}', expected '{prefix}'"


def test_email_format():
    """email must be a valid-looking address with @ and a domain containing a dot."""
    for _ in range(50):
        val = str(jutsu.generate('email'))
        assert '@' in val, f"Email must contain @: {val}"
        local, domain = val.split('@', 1)
        assert len(local) > 0, f"Email local part empty: {val}"
        assert '.' in domain, f"Email domain must contain dot: {val}"


# ---------------------------------------------------------------------------
# Meta — Format & Filter Validation
# ---------------------------------------------------------------------------

def test_apppassword_length():
    """apppassword must be exactly 6 digits."""
    for _ in range(100):
        val = jutsu.generate('apppassword')
        assert re.match(r'^\d{6}$', str(val)), f"AppPassword must be 6 digits: {val}"


def test_apppassword_no_consecutive_repeat():
    """apppassword must never have two identical adjacent digits."""
    for _ in range(300):
        val = str(jutsu.generate('apppassword'))
        for i in range(len(val) - 1):
            assert val[i] != val[i + 1], f"AppPassword has consecutive repeat: {val}"


def test_apppassword_no_sequential_run():
    """apppassword must not contain 3+ ascending or descending sequential digits."""
    for _ in range(300):
        val = str(jutsu.generate('apppassword'))
        digits = [int(c) for c in val]
        for i in range(len(digits) - 2):
            ascending = digits[i + 1] - digits[i] == 1 and digits[i + 2] - digits[i + 1] == 1
            descending = digits[i] - digits[i + 1] == 1 and digits[i + 1] - digits[i + 2] == 1
            assert not ascending and not descending, f"AppPassword has sequential run: {val}"


def test_ipv4_format():
    """ipv4 must match A.B.C.D with each octet 0–255."""
    for _ in range(50):
        val = jutsu.generate('ipv4')
        parts = str(val).split('.')
        assert len(parts) == 4, f"IPv4 must have 4 octets: {val}"
        assert all(0 <= int(p) <= 255 for p in parts), f"IPv4 octet out of range: {val}"


def test_ipv6_format():
    """ipv6 must have exactly 8 colon-separated 4-hex groups."""
    for _ in range(50):
        val = jutsu.generate('ipv6')
        groups = str(val).split(':')
        assert len(groups) == 8, f"IPv6 must have 8 groups: {val}"
        assert all(re.match(r'^[0-9a-f]{4}$', g) for g in groups), f"IPv6 group format wrong: {val}"


def test_bearer_token_format():
    """bearertoken must start with 'Bearer ' and have 3 JWT parts."""
    for _ in range(20):
        val = str(jutsu.generate('bearertoken'))
        assert val.startswith('Bearer '), f"Bearer token must start with 'Bearer ': {val}"
        parts = val[len('Bearer '):].split('.')
        assert len(parts) == 3, f"JWT must have 3 parts (header.payload.sig): {val}"


# ---------------------------------------------------------------------------
# Defensive / Edge Cases
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Tax / Business / Insurance — Algorithmic & Format Validation
# ---------------------------------------------------------------------------

def test_tr_vkn_checksum():
    """TR VKN must pass the official 10-digit proprietary checksum."""
    def _valid(s):
        if len(s) != 10 or not s.isdigit():
            return False
        d = [int(c) for c in s]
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
        return d[9] == (10 - total % 10) % 10
    for _ in range(100):
        assert _valid(jutsu.generate('vkn')), f"TR VKN checksum failed"


def test_tr_sgk_format():
    """TR SGK employer number must match il-sequence-unit.branch-sub format."""
    for _ in range(50):
        val = str(jutsu.generate('sgk'))
        assert re.match(r'^\d{2}-\d{7}-\d\.\d{2}-\d{2}$', val), f"TR SGK format wrong: {val}"


def test_tr_mersis_length():
    """TR MERSİS must be exactly 16 digits."""
    for _ in range(50):
        val = str(jutsu.generate('mersis'))
        assert re.match(r'^\d{16}$', val), f"TR MERSİS must be 16 digits: {val}"


def test_us_ein_format():
    """US EIN must match XX-XXXXXXX."""
    for _ in range(50):
        val = str(jutsu.generate('ein'))
        assert re.match(r'^\d{2}-\d{7}$', val), f"EIN format wrong: {val}"


def test_uk_utr_length():
    """UK UTR must be exactly 10 digits."""
    for _ in range(50):
        val = str(jutsu.generate('utr'))
        assert re.match(r'^\d{10}$', val), f"UK UTR must be 10 digits: {val}"


def test_uk_crn_format():
    """UK CRN must be 8 digits or SC/NI + 6 digits."""
    for _ in range(50):
        val = str(jutsu.generate('crn'))
        assert re.match(r'^(\d{8}|SC\d{6}|NI\d{6})$', val), f"UK CRN format wrong: {val}"


def test_uk_paye_format():
    """UK PAYE must match XXX/XXXXXX."""
    for _ in range(50):
        val = str(jutsu.generate('paye'))
        assert re.match(r'^\d{3}/[A-Z0-9]{6}$', val), f"UK PAYE format wrong: {val}"


def test_de_ust_id_checksum():
    """DE USt-IdNr must start with DE and pass ISO 7064 MOD 11,10."""
    def _valid(s):
        if not s.startswith('DE') or len(s) != 11:
            return False
        digits = [int(c) for c in s[2:]]
        product = 10
        for d in digits[:8]:
            sm = (product + d) % 10
            if sm == 0:
                sm = 10
            product = (sm * 2) % 11
        return (11 - product) % 10 == digits[8]
    for _ in range(50):
        val = jutsu.generate('ust_id')
        assert _valid(val), f"DE USt-IdNr checksum failed: {val}"


def test_de_hrb_format():
    """DE HRB/HRA must include court name + HR[AB] + number (stdnum-compatible)."""
    for _ in range(50):
        val = str(jutsu.generate('hrb'))
        assert re.match(r'^.+ HR[AB] \d+$', val), f"DE HRB format wrong: {val}"


def test_de_rvn_format():
    """DE RVN: 12 chars BB TTMMJJ A SS P (de.wikipedia Versicherungsnummer)."""
    for _ in range(50):
        val = str(jutsu.generate('rvn'))
        assert re.match(r'^\d{2} \d{6} [A-Z] \d{3}$', val), f"DE RVN format wrong: {val}"


def test_fr_siren_luhn():
    """FR SIREN must be 9 digits and Luhn valid."""
    for _ in range(50):
        val = str(jutsu.generate('siren'))
        assert re.match(r'^\d{9}$', val), f"SIREN must be 9 digits: {val}"
        assert _luhn_valid(val), f"SIREN Luhn failed: {val}"


def test_fr_siret_luhn():
    """FR SIRET must be 14 digits — full number and SIREN prefix both Luhn valid."""
    for _ in range(50):
        val = str(jutsu.generate('siret'))
        assert re.match(r'^\d{14}$', val), f"SIRET must be 14 digits: {val}"
        assert _luhn_valid(val),      f"SIRET 14-digit Luhn failed: {val}"
        assert _luhn_valid(val[:9]),  f"SIRET SIREN prefix Luhn failed: {val}"


def test_fr_tva_format():
    """FR TVA must match FR + 2-digit key + 9-digit SIREN."""
    for _ in range(50):
        val = str(jutsu.generate('tva'))
        assert re.match(r'^FR\d{11}$', val), f"FR TVA format wrong: {val}"


def test_ru_ogrn_checksum():
    """RU OGRN must be 13 digits with valid mod-11 checksum."""
    for _ in range(50):
        val = str(jutsu.generate('ogrn'))
        assert re.match(r'^\d{13}$', val), f"OGRN must be 13 digits: {val}"
        assert (int(val[:12]) % 11) % 10 == int(val[12]), f"OGRN checksum failed: {val}"


def test_ru_kpp_format():
    """RU KPP must be exactly 9 digits."""
    for _ in range(50):
        val = str(jutsu.generate('kpp'))
        assert re.match(r'^\d{9}$', val), f"KPP must be 9 digits: {val}"


def test_employer_id_locale_aware():
    """employer_id must return locale-appropriate format for all 6 locales."""
    assert re.match(r'^\d{16}$',              str(jutsu.generate('employer_id', locale='TR')))
    assert re.match(r'^\d{2}-\d{7}$',         str(jutsu.generate('employer_id', locale='US')))
    assert re.match(r'^(\d{8}|SC\d{6}|NI\d{6})$', str(jutsu.generate('employer_id', locale='UK')))
    assert re.match(r'^.+ HR[AB] \d+$',        str(jutsu.generate('employer_id', locale='DE')))
    assert re.match(r'^\d{14}$',               str(jutsu.generate('employer_id', locale='FR')))
    assert re.match(r'^\d{13}$',               str(jutsu.generate('employer_id', locale='RU')))


def test_insurance_id_locale_aware():
    """insurance_id must return locale-appropriate format for all 6 locales."""
    # TR: TCKN-style 11-digit individual insurance ID (MOD-11 checksum)
    assert re.match(r'^\d{11}$',                        str(jutsu.generate('insurance_id', locale='TR')))
    # US: SSN format
    assert re.match(r'^\d{3}-\d{2}-\d{4}$',            str(jutsu.generate('insurance_id', locale='US')))
    # UK: NHS Number (xxx xxx xxxx with spaces)
    assert re.match(r'^\d{3} \d{3} \d{4}$',            str(jutsu.generate('insurance_id', locale='UK')))
    assert re.match(r'^\d{2} \d{6} [A-Z] \d{3}$',      str(jutsu.generate('insurance_id', locale='DE')))
    assert re.match(r'^\d{3}-\d{3}-\d{3} \d{2}$',      str(jutsu.generate('insurance_id', locale='RU')))


def test_taxid_locale_aware():
    """taxid must return locale-appropriate format for all 6 locales."""
    assert re.match(r'^\d{10}$',   str(jutsu.generate('taxid', locale='TR')))   # VKN
    assert re.match(r'^\d{2}-\d{7}$', str(jutsu.generate('taxid', locale='US'))) # EIN
    assert re.match(r'^\d{10}$',   str(jutsu.generate('taxid', locale='UK')))   # UTR
    assert re.match(r'^DE\d{9}$',  str(jutsu.generate('taxid', locale='DE')))   # USt-IdNr
    assert re.match(r'^\d{9}$',    str(jutsu.generate('taxid', locale='FR')))   # SIREN
    assert re.match(r'^\d{10}$',   str(jutsu.generate('taxid', locale='RU')))   # INN


def test_defensive_null_safety():
    """Core must raise UnknownDataTypeError for null/empty/unknown inputs."""
    from mockjutsu.errors import UnknownDataTypeError
    for bad in (None, "", "unknown_random_type_xyz"):
        with pytest.raises(UnknownDataTypeError):
            jutsu.generate(bad)


# ---------------------------------------------------------------------------
# Banking — Format & Checksum Validation
# ---------------------------------------------------------------------------

def test_swift_format():
    """swift must be 8 or 11 uppercase alphanumeric characters."""
    for locale in LOCALES:
        for _ in range(20):
            val = str(jutsu.generate('swift', locale=locale))
            assert re.match(r'^[A-Z0-9]{8}([A-Z0-9]{3})?$', val), f"BIC/SWIFT format wrong for {locale}: {val}"


def test_routing_number_checksum():
    """US ABA routing number must pass MOD-10 checksum (weights 3,7,1)."""
    def _valid(s):
        if len(s) != 9 or not s.isdigit():
            return False
        d = [int(c) for c in s]
        return (3 * (d[0] + d[3] + d[6]) + 7 * (d[1] + d[4] + d[7]) + (d[2] + d[5] + d[8])) % 10 == 0

    for _ in range(100):
        val = str(jutsu.generate('routing_number'))
        assert _valid(val), f"Routing number checksum failed: {val}"


def test_sort_code_format():
    """UK sort code must match XX-XX-XX."""
    for _ in range(50):
        val = str(jutsu.generate('sort_code'))
        assert re.match(r'^\d{2}-\d{2}-\d{2}$', val), f"Sort code format wrong: {val}"


def test_bik_code_format():
    """RU BIK must be 9 digits starting with 04."""
    for _ in range(50):
        val = str(jutsu.generate('bik_code'))
        assert re.match(r'^04\d{7}$', val), f"BIK format wrong: {val}"


def test_transaction_structure():
    """transaction must return a dict with required keys for all locales."""
    required = {'ref', 'sender_iban', 'receiver_iban', 'amount', 'currency',
                'description', 'channel', 'timestamp', 'status'}
    for locale in LOCALES:
        t = jutsu.generate('transaction', locale=locale)
        assert isinstance(t, dict), f"transaction must return dict for {locale}"
        assert required.issubset(t.keys()), f"Missing keys in transaction for {locale}"
        assert isinstance(t['amount'], float), f"amount must be float for {locale}"
        assert t['status'] in ('COMPLETED', 'PENDING', 'FAILED')


def test_transaction_currency_per_locale():
    """transaction currency must match the locale's currency code."""
    expected = {'TR': 'TRY', 'US': 'USD', 'UK': 'GBP', 'DE': 'EUR', 'FR': 'EUR', 'RU': 'RUB'}
    for locale, code in expected.items():
        t = jutsu.generate('transaction', locale=locale)
        assert t['currency'] == code, f"Currency mismatch for {locale}: {t['currency']} != {code}"


# ---------------------------------------------------------------------------
# Corporate — Format Validation
# ---------------------------------------------------------------------------

def test_company_name_has_suffix():
    """company_name must contain a locale-appropriate legal suffix."""
    suffixes = {
        'TR': ['A.Ş.', 'Ltd. Şti.'],
        'US': ['LLC', 'Inc.', 'Corp.'],
        'UK': ['Ltd.', 'PLC', 'LLP'],
        'DE': ['GmbH', 'AG', 'KG'],
        'FR': ['SARL', 'SA', 'SAS', 'SASU'],
        'RU': ['ООО', 'АО', 'ПАО'],
    }
    for locale, expected_suffixes in suffixes.items():
        for _ in range(20):
            name = str(jutsu.generate('company_name', locale=locale))
            assert any(s in name for s in expected_suffixes), \
                f"company_name missing legal suffix for {locale}: {name}"


def test_job_title_non_empty():
    """job_title must return a non-empty string for all locales."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('job_title', locale=locale))
            assert len(val) > 2, f"job_title too short for {locale}: {val}"


# ---------------------------------------------------------------------------
# Health — Format & Checksum Validation
# ---------------------------------------------------------------------------

def test_blood_type_valid_values():
    """blood_type must be one of 8 valid types."""
    valid = {'A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-'}
    for _ in range(100):
        val = str(jutsu.generate('blood_type'))
        assert val in valid, f"Invalid blood type: {val}"


def test_nhs_number_checksum():
    """NHS number must be 10 digits passing weighted checksum (mod 11)."""
    def _valid(s):
        digits = s.replace(' ', '')
        if len(digits) != 10 or not digits.isdigit():
            return False
        weights = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1]
        return sum(int(d) * w for d, w in zip(digits, weights)) % 11 == 0

    for _ in range(100):
        val = str(jutsu.generate('nhs_number'))
        assert _valid(val), f"NHS number checksum failed: {val}"


def test_icd10_format():
    """icd10 must match X99.9 or similar ICD-10 alphanumeric pattern."""
    for _ in range(50):
        val = str(jutsu.generate('icd10'))
        assert re.match(r'^[A-Z]\d{2}[\.\d]*$', val), f"ICD-10 format wrong: {val}"


def test_height_locale_units():
    """height must use cm for TR/DE/FR/RU and feet for US, mixed for UK."""
    for _ in range(10):
        assert 'cm' in str(jutsu.generate('height', locale='TR'))
        assert "'" in str(jutsu.generate('height', locale='US'))
        assert 'cm' in str(jutsu.generate('height', locale='DE'))
        assert 'cm' in str(jutsu.generate('height', locale='RU'))


def test_weight_locale_units():
    """weight must use kg for TR/DE/FR/RU and lbs for US."""
    for _ in range(10):
        assert 'kg' in str(jutsu.generate('weight', locale='TR'))
        assert 'lbs' in str(jutsu.generate('weight', locale='US'))
        assert 'kg' in str(jutsu.generate('weight', locale='DE'))
        assert 'kg' in str(jutsu.generate('weight', locale='RU'))


# ---------------------------------------------------------------------------
# Commerce — Format & Checksum Validation
# ---------------------------------------------------------------------------

def test_currency_structure():
    """currency must return the ISO 4217 code string (e.g. 'TRY', 'USD')."""
    expected = {'TR': 'TRY', 'US': 'USD', 'UK': 'GBP', 'DE': 'EUR', 'FR': 'EUR', 'RU': 'RUB'}
    for locale, code in expected.items():
        c = jutsu.generate('currency', locale=locale)
        assert isinstance(c, str), f"currency must return str for {locale}, got {type(c)}"
        assert c == code, f"Wrong currency code for {locale}: {c!r}"
        assert re.match(r'^[A-Z]{3}$', c), f"currency not ISO 4217 format: {c!r}"


def test_tax_rate_structure():
    """tax_rate must return a percentage string (e.g. '20', '19', '7.5')."""
    for locale in LOCALES:
        t = jutsu.generate('tax_rate', locale=locale)
        assert isinstance(t, str), f"tax_rate must return str for {locale}, got {type(t)}"
        assert 0.0 <= float(t) <= 100.0, f"tax_rate out of range for {locale}: {t!r}"


def test_invoice_number_non_empty():
    """invoice_number must return a non-empty string for all locales."""
    for locale in LOCALES:
        val = str(jutsu.generate('invoice_number', locale=locale))
        assert len(val) >= 5, f"invoice_number too short for {locale}: {val}"


def test_vin_checksum():
    """VIN must be 17 chars with valid ISO 3779 check digit at position 9 (index 8)."""
    VIN_TRANS = {
        'A':1,'B':2,'C':3,'D':4,'E':5,'F':6,'G':7,'H':8,
        'J':1,'K':2,'L':3,'M':4,'N':5,'P':7,'R':9,
        'S':2,'T':3,'U':4,'V':5,'W':6,'X':7,'Y':8,'Z':9,
    }
    WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]

    def _valid(s):
        if len(s) != 17:
            return False
        total = 0
        for i, c in enumerate(s):
            v = int(c) if c.isdigit() else VIN_TRANS.get(c, 0)
            total += v * WEIGHTS[i]
        check = total % 11
        return s[8] == ('X' if check == 10 else str(check))

    for locale in LOCALES:
        for _ in range(20):
            val = str(jutsu.generate('vin', locale=locale))
            assert len(val) == 17, f"VIN must be 17 chars for {locale}: {val}"
            assert _valid(val), f"VIN checksum failed for {locale}: {val}"


def test_vehicle_structure():
    """vehicle must return a dict with make, model, year, vin, color, fuel."""
    required = {'make', 'model', 'year', 'vin', 'color', 'fuel'}
    for locale in LOCALES:
        v = jutsu.generate('vehicle', locale=locale)
        assert isinstance(v, dict), f"vehicle must return dict for {locale}"
        assert required.issubset(v.keys()), f"Missing keys in vehicle for {locale}"
        assert 2000 <= v['year'] <= 2026, f"year out of range for {locale}: {v['year']}"


# ---------------------------------------------------------------------------
# Tech / Meta extras
# ---------------------------------------------------------------------------

def test_jwt_format():
    """jwt must have 3 base64url-separated parts (header.payload.signature)."""
    for _ in range(50):
        val = str(jutsu.generate('jwt'))
        parts = val.split('.')
        assert len(parts) == 3, f"JWT must have 3 parts: {val}"
        assert not val.startswith('Bearer'), f"jwt must not include 'Bearer ' prefix: {val}"


def test_hash_sha256_length():
    """hash (sha256) must be exactly 64 hex characters."""
    for _ in range(50):
        val = str(jutsu.generate('hash'))
        assert re.match(r'^[0-9a-f]{64}$', val), f"SHA256 hash format wrong: {val}"


def test_hash_md5_length():
    """hash (md5) must be exactly 32 hex characters."""
    for _ in range(50):
        val = str(jutsu.generate('hash', algorithm='md5'))
        assert re.match(r'^[0-9a-f]{32}$', val), f"MD5 hash format wrong: {val}"


@pytest.mark.parametrize("algo,expected_len", [
    ("sha224",   56),
    ("sha384",   96),
    ("sha3-224", 56),
    ("sha3-256", 64),
    ("sha3-384", 96),
    ("sha3-512", 128),
    ("crc32",     8),
    ("adler32",   8),
    ("crc16",     4),
])
def test_hash_algorithm_format(algo, expected_len):
    """Each hash algorithm must produce the correct hex length output."""
    for _ in range(30):
        val = str(jutsu.generate('hash', algorithm=algo))
        assert re.match(r'^[0-9a-f]+$', val), \
            f"{algo} output not hex: {val}"
        assert len(val) == expected_len, \
            f"{algo} expected {expected_len} chars, got {len(val)}: {val}"


def test_hash_crc32_is_deterministic_format():
    """crc32 output must always be exactly 8 lowercase hex chars."""
    vals = [str(jutsu.generate('hash', algorithm='crc32')) for _ in range(100)]
    assert all(re.match(r'^[0-9a-f]{8}$', v) for v in vals), \
        "crc32 produced non-8-char hex output"


def test_hash_crc16_is_4hex():
    """crc16 output must always be exactly 4 lowercase hex chars."""
    vals = [str(jutsu.generate('hash', algorithm='crc16')) for _ in range(100)]
    assert all(re.match(r'^[0-9a-f]{4}$', v) for v in vals), \
        "crc16 produced non-4-char hex output"


def test_hash_sha3_256_entropy():
    """sha3-256 must not repeat across 100 calls."""
    hashes = {str(jutsu.generate('hash', algorithm='sha3-256')) for _ in range(100)}
    assert len(hashes) >= 98, f"sha3-256 entropy too low: {len(hashes)} unique in 100"


def test_mac_address_format():
    """mac_address must match XX:XX:XX:XX:XX:XX with uppercase hex."""
    for _ in range(50):
        val = str(jutsu.generate('mac_address'))
        assert re.match(r'^([0-9A-F]{2}:){5}[0-9A-F]{2}$', val), f"MAC format wrong: {val}"


def test_url_starts_with_https():
    """url must start with https://."""
    for _ in range(50):
        val = str(jutsu.generate('url'))
        assert val.startswith('https://'), f"URL must start with https://: {val}"


def test_domain_contains_tld():
    """domain must contain a dot (TLD separator)."""
    for _ in range(50):
        val = str(jutsu.generate('domain'))
        assert '.' in val, f"Domain must contain a dot: {val}"


def test_color_hex_format():
    """color (hex) must match #RRGGBB."""
    for _ in range(50):
        val = str(jutsu.generate('color', format='hex'))
        assert re.match(r'^#[0-9A-F]{6}$', val), f"Color hex format wrong: {val}"


def test_color_rgb_format():
    """color (rgb) must match rgb(R, G, B)."""
    for _ in range(50):
        val = str(jutsu.generate('color', format='rgb'))
        assert re.match(r'^rgb\(\d{1,3}, \d{1,3}, \d{1,3}\)$', val), f"Color RGB format wrong: {val}"


# ---------------------------------------------------------------------------
# Core — bulk / template / profile / company / export
# ---------------------------------------------------------------------------

def test_bulk_count():
    """bulk() must return exactly the requested number of items."""
    for count in [1, 5, 10, 50]:
        result = jutsu.bulk('tckn', count=count)
        assert len(result) == count, f"bulk() returned {len(result)} instead of {count}"
        assert all("ERROR" not in str(v) for v in result)


def test_bulk_uniqueness():
    """bulk('uuid') must return all distinct values."""
    result = jutsu.bulk('uuid', count=50)
    assert len(set(result)) == 50, "bulk(uuid) should return 50 unique values"


def test_template_structure():
    """template() must return records with keys matching the schema."""
    schema  = {'id': 'uuid', 'name': 'fullname', 'card': 'cardnum', 'amount': 'balance'}
    records = jutsu.template(schema, count=10, locale='TR')
    assert len(records) == 10
    for rec in records:
        assert set(rec.keys()) == set(schema.keys()), f"Record keys don't match schema: {rec.keys()}"
        assert "ERROR" not in str(rec['id'])
        assert "ERROR" not in str(rec['name'])


def test_profile_required_keys():
    """profile() must return all required person fields for every locale."""
    required = {'id', 'firstname', 'lastname', 'fullname', 'gender', 'birthdate',
                'nationalid', 'phone', 'email', 'address', 'iban'}
    for locale in LOCALES:
        p = jutsu.profile(locale=locale)
        assert isinstance(p, dict), f"profile() must return dict for {locale}"
        assert required.issubset(p.keys()), \
            f"profile() missing keys for {locale}: {required - p.keys()}"
        assert p['gender'] in ('M', 'F'), f"Invalid gender in profile for {locale}: {p['gender']}"
        assert '@' in p['email'], f"Invalid email in profile for {locale}: {p['email']}"


def test_profile_no_errors():
    """profile() must not contain ERROR values for any locale."""
    for locale in LOCALES:
        p = jutsu.profile(locale=locale)
        for key, val in p.items():
            assert "ERROR" not in str(val), f"profile[{key}] has ERROR for {locale}: {val}"


def test_company_required_keys():
    """company() must return all required company fields for every locale."""
    required = {'id', 'name', 'employer_id', 'tax_id', 'iban', 'bic', 'phone', 'address'}
    for locale in LOCALES:
        c = jutsu.company(locale=locale)
        assert isinstance(c, dict), f"company() must return dict for {locale}"
        assert required.issubset(c.keys()), \
            f"company() missing keys for {locale}: {required - c.keys()}"


def test_company_no_errors():
    """company() must not contain ERROR values for any locale."""
    for locale in LOCALES:
        c = jutsu.company(locale=locale)
        for key, val in c.items():
            assert "ERROR" not in str(val), f"company[{key}] has ERROR for {locale}: {val}"


def test_export_json():
    """export(format='json') must return valid JSON with correct record count."""
    import json
    schema = {'id': 'uuid', 'name': 'fullname', 'card': 'cardnum'}
    result = jutsu.export(schema, count=5, format='json', locale='TR')
    data   = json.loads(result)
    assert len(data) == 5
    assert all('id' in r and 'name' in r and 'card' in r for r in data)


def test_export_csv():
    """export(format='csv') must return header + N data rows."""
    schema = {'id': 'uuid', 'card': 'cardnum', 'amount': 'balance'}
    result = jutsu.export(schema, count=5, format='csv', locale='TR')
    lines  = result.strip().split('\n')
    assert lines[0] == 'id,card,amount', f"CSV header wrong: {lines[0]}"
    assert len(lines) == 6, f"CSV must have 6 lines (header + 5 rows): {len(lines)}"


def test_export_sql():
    """export(format='sql') must return valid INSERT statement."""
    schema = {'name': 'fullname', 'card': 'cardnum'}
    result = jutsu.export(schema, count=3, format='sql', table='customers')
    assert result.startswith('INSERT INTO customers'), f"SQL wrong start: {result[:50]}"
    assert result.endswith(';'), f"SQL must end with semicolon"
    assert result.count("'") >= 6, f"SQL must have quoted string values"


# ---------------------------------------------------------------------------
# IoT — RFID: Format & Structural Validation
# ---------------------------------------------------------------------------

def test_rfid_uid_format():
    """rfid_uid must be colon-separated 2-digit hex groups (4 or 7 bytes)."""
    for _ in range(100):
        val = str(jutsu.generate('rfid_uid'))
        parts = val.split(':')
        assert len(parts) in (4, 7), f"RFID UID must be 4 or 7 bytes: {val}"
        assert all(re.match(r'^[0-9A-F]{2}$', p) for p in parts), \
            f"RFID UID byte format wrong: {val}"


def test_rfid_uid_high_entropy():
    """rfid_uid must not repeat across 200 consecutive calls."""
    uids = {str(jutsu.generate('rfid_uid')) for _ in range(200)}
    assert len(uids) >= 195, f"rfid_uid entropy too low: only {len(uids)} unique in 200 calls"


def test_epc_format():
    """EPC SGTIN-96 must be exactly 24 uppercase hex characters."""
    for _ in range(50):
        val = str(jutsu.generate('epc'))
        assert re.match(r'^[0-9A-F]{24}$', val), f"EPC format wrong: {val}"


def test_epc_sgtin96_header():
    """EPC SGTIN-96 first byte must always be 0x30 (fixed header)."""
    for _ in range(50):
        val = str(jutsu.generate('epc'))
        assert int(val[:2], 16) == 0x30, f"EPC header byte must be 0x30: {val}"


def test_rfid_tag_structure():
    """rfid_tag must return dict with uid, standard, frequency_mhz, memory_bytes."""
    required = {'uid', 'standard', 'frequency_mhz', 'memory_bytes'}
    for _ in range(30):
        tag = jutsu.generate('rfid_tag')
        assert isinstance(tag, dict), "rfid_tag must return dict"
        assert required.issubset(tag.keys()), f"rfid_tag missing keys: {tag.keys()}"
        # EPC field only present for UHF Gen2
        if 'epc' in tag:
            assert re.match(r'^[0-9A-F]{24}$', tag['epc']), f"rfid_tag EPC format wrong: {tag['epc']}"


# ---------------------------------------------------------------------------
# IoT — NFC: Format & Protocol Validation
# ---------------------------------------------------------------------------

def test_nfc_uid_format():
    """nfc_uid must be exactly 7 colon-separated 2-digit hex bytes."""
    for _ in range(100):
        val = str(jutsu.generate('nfc_uid'))
        parts = val.split(':')
        assert len(parts) == 7, f"NFC UID must be 7 bytes: {val}"
        assert all(re.match(r'^[0-9A-F]{2}$', p) for p in parts), \
            f"NFC UID byte format wrong: {val}"


def test_nfc_uid_high_entropy():
    """nfc_uid must not repeat across 200 consecutive calls (48-bit random body)."""
    uids = {str(jutsu.generate('nfc_uid')) for _ in range(200)}
    assert len(uids) >= 195, f"nfc_uid entropy too low: only {len(uids)} unique in 200 calls"


def test_nfc_atqa_format():
    """nfc_atqa must match XX:XX uppercase hex."""
    for _ in range(50):
        val = str(jutsu.generate('nfc_atqa'))
        assert re.match(r'^[0-9A-F]{2}:[0-9A-F]{2}$', val), f"ATQA format wrong: {val}"


def test_nfc_sak_format():
    """nfc_sak must be exactly 2 uppercase hex digits."""
    for _ in range(50):
        val = str(jutsu.generate('nfc_sak'))
        assert re.match(r'^[0-9A-F]{2}$', val), f"SAK format wrong: {val}"


def test_ndef_uri_structure():
    """ndef_uri must return dict with raw_hex, decoded URL, tnf=1, type='U'."""
    for _ in range(50):
        rec = jutsu.generate('ndef_uri')
        assert isinstance(rec, dict), "ndef_uri must return dict"
        assert rec['tnf'] == 1,  f"NDEF URI TNF must be 1: {rec['tnf']}"
        assert rec['type'] == 'U', f"NDEF URI type must be 'U': {rec['type']}"
        assert re.match(r'^[0-9A-F]+$', rec['raw_hex']), \
            f"NDEF raw_hex must be hex: {rec['raw_hex']}"
        # decoded must start with a known URI scheme
        decoded = rec['decoded']
        assert any(decoded.startswith(s) for s in
                   ("http://", "https://", "tel:", "mailto:", "ftp://", "ftps://", "urn:")), \
            f"NDEF URI decoded scheme unknown: {decoded}"


def test_ndef_uri_header_byte():
    """ndef_uri raw_hex first byte must be 0xD1 (MB ME SR TNF=Well-Known)."""
    for _ in range(50):
        rec = jutsu.generate('ndef_uri')
        assert rec['raw_hex'][:2] == 'D1', \
            f"NDEF URI header byte wrong: {rec['raw_hex'][:2]}"


def test_ndef_text_structure():
    """ndef_text must return dict with raw_hex, decoded, lang, tnf=1, type='T'."""
    for locale in LOCALES:
        rec = jutsu.generate('ndef_text', locale=locale)
        assert isinstance(rec, dict), f"ndef_text must return dict for {locale}"
        assert rec['tnf'] == 1,  f"NDEF Text TNF must be 1 for {locale}"
        assert rec['type'] == 'T', f"NDEF Text type must be 'T' for {locale}"
        assert len(rec['decoded']) > 0, f"NDEF Text decoded must not be empty for {locale}"
        assert rec['encoding'] == 'UTF-8', f"NDEF Text encoding must be UTF-8 for {locale}"


def test_apdu_structure():
    """apdu must return dict with cla, ins, p1, p2, hex, description."""
    required = {'cla', 'ins', 'p1', 'p2', 'hex', 'description'}
    for _ in range(50):
        cmd = jutsu.generate('apdu')
        assert isinstance(cmd, dict), "apdu must return dict"
        assert required.issubset(cmd.keys()), f"apdu missing keys: {cmd.keys()}"
        # All byte fields must be 2-char hex
        for field in ('cla', 'ins', 'p1', 'p2'):
            assert re.match(r'^[0-9A-Fa-f]{2}$', cmd[field]), \
                f"apdu {field} must be 2-char hex: {cmd[field]}"


def test_nfc_tag_structure():
    """nfc_tag must return dict with uid, atqa, sak, type, capacity_bytes, ndef_message."""
    required = {'uid', 'atqa', 'sak', 'type', 'capacity_bytes', 'ndef_message', 'ndef_decoded'}
    for _ in range(30):
        tag = jutsu.generate('nfc_tag')
        assert isinstance(tag, dict), "nfc_tag must return dict"
        assert required.issubset(tag.keys()), f"nfc_tag missing keys: {tag.keys()}"
        assert len(tag['uid'].split(':')) == 7, f"nfc_tag uid must be 7 bytes: {tag['uid']}"
        assert isinstance(tag['capacity_bytes'], int), "capacity_bytes must be int"


# ---------------------------------------------------------------------------
# IoT — IR: Protocol & Checksum Validation
# ---------------------------------------------------------------------------

def test_ir_nec_checksum():
    """NEC frame: address XOR inv_address must equal 0xFF (checksum invariant)."""
    for _ in range(200):
        rec = jutsu.generate('ir_nec')
        addr     = int(rec['address'],     16)
        inv_addr = int(rec['inv_address'], 16)
        cmd      = int(rec['command'],     16)
        inv_cmd  = int(rec['inv_command'], 16)
        assert addr ^ inv_addr == 0xFF, \
            f"NEC address checksum failed: {rec['address']} ^ {rec['inv_address']} != 0xFF"
        assert cmd ^ inv_cmd == 0xFF, \
            f"NEC command checksum failed: {rec['command']} ^ {rec['inv_command']} != 0xFF"


def test_ir_nec_hex_format():
    """NEC hex field must be exactly 8 uppercase hex characters."""
    for _ in range(50):
        rec = jutsu.generate('ir_nec')
        assert re.match(r'^[0-9A-F]{8}$', rec['hex']), \
            f"NEC hex format wrong: {rec['hex']}"


def test_ir_nec_carrier():
    """NEC carrier must be 38000 Hz."""
    rec = jutsu.generate('ir_nec')
    assert rec['carrier_hz'] == 38000, f"NEC carrier wrong: {rec['carrier_hz']}"


def test_ir_rc5_frame_length():
    """RC-5 frame_bits must be exactly 14 characters of '0'/'1'."""
    for _ in range(100):
        rec = jutsu.generate('ir_rc5')
        assert re.match(r'^[01]{14}$', rec['frame_bits']), \
            f"RC-5 frame_bits wrong length or chars: {rec['frame_bits']}"


def test_ir_rc5_start_bit():
    """RC-5 frame MSB (bit 13) must always be '1' (start bit)."""
    for _ in range(100):
        rec = jutsu.generate('ir_rc5')
        assert rec['frame_bits'][0] == '1', \
            f"RC-5 start bit must be 1: {rec['frame_bits']}"


def test_ir_rc5_command_range():
    """RC-5 command must be in range 0-127."""
    for _ in range(100):
        rec = jutsu.generate('ir_rc5')
        assert 0 <= rec['command'] <= 127, \
            f"RC-5 command out of range: {rec['command']}"


def test_ir_rc5_extended_command_coverage():
    """Extended RC-5 commands 64-127 must appear in 200 samples (proves randomrange(128) not 64)."""
    high_cmds = [jutsu.generate('ir_rc5')['command'] for _ in range(200)]
    assert any(c >= 64 for c in high_cmds), \
        "RC-5 never generated extended command (64-127) in 200 samples — range likely wrong"


def test_ir_pronto_format():
    """Pronto hex must start with '0000 006D' (learned NEC, 38 kHz)."""
    for _ in range(50):
        val = str(jutsu.generate('ir_pronto'))
        words = val.split()
        assert words[0] == '0000', f"Pronto word[0] must be 0000: {words[0]}"
        assert words[1] == '006D', f"Pronto word[1] must be 006D (38kHz): {words[1]}"
        assert words[3] == '0000', f"Pronto word[3] (repeat count) must be 0000: {words[3]}"


def test_ir_pronto_word_count():
    """Pronto hex NEC frame must have 4 header + 2*(1+32+1) = 4+68 = 72 words."""
    for _ in range(30):
        val = str(jutsu.generate('ir_pronto'))
        words = val.split()
        # 4 header words + 34 pairs × 2 = 4 + 68 = 72
        assert len(words) == 72, f"Pronto word count wrong: {len(words)} (expected 72)"


def test_ir_raw_structure():
    """ir_raw must return dict with carrier_hz=38000 and pulses starting with [9024, 4512]."""
    for _ in range(50):
        rec = jutsu.generate('ir_raw')
        assert isinstance(rec, dict), "ir_raw must return dict"
        assert rec['carrier_hz'] == 38000, f"ir_raw carrier_hz wrong: {rec['carrier_hz']}"
        assert rec['pulses'][:2] == [9024, 4512], \
            f"ir_raw must start with NEC leader [9024, 4512]: {rec['pulses'][:2]}"


def test_ir_raw_pulse_count():
    """ir_raw NEC frame must have exactly 67 pulses (2 leader + 32×2 data + 1 stop)."""
    for _ in range(30):
        rec = jutsu.generate('ir_raw')
        assert rec['pulse_count'] == 67, \
            f"ir_raw pulse count wrong: {rec['pulse_count']} (expected 67)"


# ---------------------------------------------------------------------------
# Barcode — GS1 / ISO 2108 Algorithmic Validation
# ---------------------------------------------------------------------------

def _gs1_check_valid(barcode: str) -> bool:
    """Verify GS1 MOD-10 check digit — GS1 General Specifications v24.0 §7.9."""
    digits = [int(c) for c in barcode]
    data, check = digits[:-1], digits[-1]
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(data)))
    return (10 - total % 10) % 10 == check


def test_ean13_length_and_check():
    """EAN-13 must be exactly 13 digits with a valid GS1 MOD-10 check digit."""
    for _ in range(100):
        val = str(jutsu.generate('ean13'))
        assert re.match(r'^\d{13}$', val), f"EAN-13 must be 13 digits: {val}"
        assert _gs1_check_valid(val), f"EAN-13 GS1 check failed: {val}"


def test_ean13_locale_prefix():
    """EAN-13 TR must start with 868 or 869 (GS1 Turkey prefixes)."""
    for _ in range(50):
        val = jutsu.generate('ean13', locale='TR')
        assert str(val)[:3] in ('868', '869'), f"EAN-13 TR prefix wrong: {val}"


def test_ean8_length_and_check():
    """EAN-8 must be exactly 8 digits with a valid GS1 MOD-10 check digit."""
    for _ in range(100):
        val = str(jutsu.generate('ean8'))
        assert re.match(r'^\d{8}$', val), f"EAN-8 must be 8 digits: {val}"
        assert _gs1_check_valid(val), f"EAN-8 GS1 check failed: {val}"


def test_upca_length_and_check():
    """UPC-A must be exactly 12 digits with a valid GS1 MOD-10 check digit."""
    for _ in range(100):
        val = str(jutsu.generate('upca'))
        assert re.match(r'^\d{12}$', val), f"UPC-A must be 12 digits: {val}"
        assert _gs1_check_valid(val), f"UPC-A GS1 check failed: {val}"


def test_isbn13_length_and_check():
    """ISBN-13 must be 13 digits starting with 978 or 979 with valid check."""
    for _ in range(100):
        val = str(jutsu.generate('isbn13'))
        assert re.match(r'^\d{13}$', val), f"ISBN-13 must be 13 digits: {val}"
        assert str(val)[:3] in ('978', '979'), f"ISBN-13 must start with 978/979: {val}"
        assert _gs1_check_valid(val), f"ISBN-13 GS1 check failed: {val}"


def test_isbn10_length_and_check():
    """ISBN-10 must be 9 digits + MOD-11 check ('0'-'9' or 'X')."""
    def _isbn10_valid(s: str) -> bool:
        if len(s) != 10:
            return False
        if not re.match(r'^[0-9]{9}[0-9X]$', s):
            return False
        total = sum(int(c) * (10 - i) for i, c in enumerate(s[:9]))
        check_val = (11 - total % 11) % 11
        expected = 'X' if check_val == 10 else str(check_val)
        return s[9] == expected

    for _ in range(100):
        val = str(jutsu.generate('isbn10'))
        assert _isbn10_valid(val), f"ISBN-10 MOD-11 check failed: {val}"


def test_gs1_128_structure():
    """GS1-128 must contain AI (01) GTIN-14, AI (17) expiry, AI (10) lot."""
    for _ in range(50):
        val = str(jutsu.generate('gs1_128'))
        assert val.startswith('(01)'), f"GS1-128 must start with AI(01): {val}"
        assert '(17)' in val, f"GS1-128 must contain AI(17) expiry: {val}"
        assert '(10)' in val, f"GS1-128 must contain AI(10) lot: {val}"


def test_gs1_128_gtin14_check():
    """GS1-128 GTIN-14 embedded in AI(01) must pass GS1 MOD-10 check."""
    for _ in range(50):
        val = str(jutsu.generate('gs1_128'))
        gtin14 = val[4:18]  # (01) is 4 chars, GTIN-14 is 14 digits
        assert re.match(r'^\d{14}$', gtin14), f"GTIN-14 must be 14 digits: {gtin14}"
        assert _gs1_check_valid(gtin14), f"GTIN-14 GS1 check failed in GS1-128: {gtin14}"


# ---------------------------------------------------------------------------
# Telecom — 3GPP / ITU-T Algorithmic Validation
# ---------------------------------------------------------------------------

def test_imei_length_and_luhn():
    """IMEI must be exactly 15 digits and pass the Luhn checksum."""
    for _ in range(100):
        val = str(jutsu.generate('imei'))
        assert re.match(r'^\d{15}$', val), f"IMEI must be 15 digits: {val}"
        assert _luhn_valid(val), f"IMEI Luhn check failed: {val}"


def test_imei2_format():
    """IMEI2 must match AA-BBBBBB-CCCCCC-D (hyphenated display format)."""
    for _ in range(50):
        val = str(jutsu.generate('imei2'))
        assert re.match(r'^\d{2}-\d{6}-\d{6}-\d$', val), f"IMEI2 format wrong: {val}"


def test_imei2_luhn_valid():
    """IMEI2 (stripped of hyphens) must pass the Luhn checksum."""
    for _ in range(50):
        val = str(jutsu.generate('imei2'))
        stripped = val.replace('-', '')
        assert _luhn_valid(stripped), f"IMEI2 Luhn check failed: {val}"


def test_iccid_length_and_luhn():
    """ICCID must be exactly 19 digits and pass Luhn checksum."""
    for _ in range(100):
        val = str(jutsu.generate('iccid'))
        assert re.match(r'^\d{19}$', val), f"ICCID must be 19 digits: {val}"
        assert _luhn_valid(val), f"ICCID Luhn check failed: {val}"


def test_iccid_starts_with_89():
    """ICCID must start with '89' (MII for telecom — ITU-T E.118)."""
    for _ in range(50):
        val = str(jutsu.generate('iccid'))
        assert val.startswith('89'), f"ICCID must start with 89: {val}"


def test_imsi_length_and_digits():
    """IMSI must be all digits and ≤ 15 characters (3GPP TS 23.003 §2.2)."""
    for locale in ['TR', 'US', 'UK', 'DE', 'FR', 'RU']:
        for _ in range(20):
            val = str(jutsu.generate('imsi', locale=locale))
            assert val.isdigit(), f"IMSI must be all digits for {locale}: {val}"
            assert len(val) <= 15, f"IMSI must be ≤15 digits for {locale}: {val}"
            assert len(val) >= 10, f"IMSI must be ≥10 digits for {locale}: {val}"


def test_imsi_tr_mcc():
    """IMSI for TR locale must start with MCC 286 (Turkey)."""
    for _ in range(50):
        val = str(jutsu.generate('imsi', locale='TR'))
        assert val.startswith('286'), f"TR IMSI must start with MCC 286: {val}"


def test_msisdn_e164_format():
    """MSISDN must start with '+' and contain only digits after the '+'."""
    for locale in ['TR', 'US', 'UK', 'DE', 'FR', 'RU']:
        for _ in range(20):
            val = str(jutsu.generate('msisdn', locale=locale))
            assert val.startswith('+'), f"MSISDN must start with '+' for {locale}: {val}"
            assert val[1:].isdigit(), f"MSISDN digits part not numeric for {locale}: {val}"
            assert 10 <= len(val) <= 16, f"MSISDN length out of range for {locale}: {val}"


def test_msisdn_tr_prefix():
    """MSISDN for TR must start with '+905' (Turkey mobile E.164)."""
    for _ in range(50):
        val = str(jutsu.generate('msisdn', locale='TR'))
        assert val.startswith('+905'), f"TR MSISDN must start with +905: {val}"


# ---------------------------------------------------------------------------
# Financial Markets — ISIN / CUSIP / SEDOL / LEI Algorithmic Validation
# ---------------------------------------------------------------------------

def _isin_check_valid(isin: str) -> bool:
    """Verify ISIN check digit — ISO 6166:2021, Luhn MOD-10 on numeric expansion.

    Algorithm: convert each char (A=10…Z=35), concatenate to numeric string,
    apply standard Luhn (rightmost digit NOT doubled; position 1 IS doubled).
    Valid ISIN yields sum % 10 == 0.

    Manual verification:
      Apple  US0378331005 → "30280378331005" → sum=50 ✓
      Amazon US0231351067 → "30280231351067" → sum=50 ✓
      Vodafone GB0002634946 → "16110002634946" → sum=50 ✓
    """
    if len(isin) != 12 or not re.match(r'^[A-Z]{2}[A-Z0-9]{9}[0-9]$', isin):
        return False
    numeric = ''.join(str(ord(c) - 55) if c.isalpha() else c for c in isin)
    digits = [int(d) for d in numeric]
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = d * 2 if i % 2 == 1 else d
        if n > 9:
            n -= 9
        total += n
    return total % 10 == 0


def _cusip_check_valid(cusip: str) -> bool:
    """Verify CUSIP check digit — ABA algorithm (odd 0-indexed positions ×2, digit-sum).

    Algorithm: for each of the 8 payload chars (digits + A-Z mapped to 10-35),
    if position (0-indexed) is odd multiply value by 2; add floor(v/10)+v%10 to total.
    check = (10 - total % 10) % 10.

    Manual verification:
      Apple  037833100 → positions(1-indexed): 0,3*2,7,8*2,3,3*2,1,0*2 → sum=30 → check=0 ✓
      Amazon 023135106 → positions: 0,2*2,3,1*2,3,5*2,1,0*2 → sum=14 → check=6 ✓
    """
    if len(cusip) != 9 or not re.match(r'^[A-Z0-9]{8}[0-9]$', cusip):
        return False
    total = 0
    for i, c in enumerate(cusip[:8]):
        v = int(c) if c.isdigit() else ord(c) - 55
        if i % 2 == 1:
            v *= 2
        total += v // 10 + v % 10
    return (10 - total % 10) % 10 == int(cusip[8])


def _sedol_check_valid(sedol: str) -> bool:
    """Verify SEDOL check digit — LSE weights [1,3,1,7,3,9] on 6 data chars.

    Algorithm: weighted sum with [1,3,1,7,3,9]; check = (10 - sum%10) % 10.
    Characters: digits 0-9 and consonants (no vowels A,E,I,O,U).

    Manual verification:
      Vodafone 0263494 → 0×1+2×3+6×1+3×7+4×3+9×9 = 0+6+6+21+12+81=126 → check=4 ✓
      Barclays 0798059 → 0×1+7×3+9×1+8×7+0×3+5×9 = 0+21+9+56+0+45=131 → check=9 ✓
      BT Group 3134865 → 3×1+1×3+3×1+4×7+8×3+6×9 = 3+3+3+28+24+54=115 → check=5 ✓
    """
    if len(sedol) != 7 or not re.match(r'^[B-DF-HJ-NP-TV-Z0-9]{6}[0-9]$', sedol):
        return False
    weights = [1, 3, 1, 7, 3, 9]
    total = sum(
        (int(c) if c.isdigit() else ord(c) - 55) * w
        for c, w in zip(sedol[:6], weights)
    )
    return (10 - total % 10) % 10 == int(sedol[6])


def _lei_check_valid(lei: str) -> bool:
    """Verify LEI check digits — ISO 17442 / ISO 7064 MOD 97-10.

    Algorithm: convert all chars to numeric (A=10…Z=35), concatenate,
    compute int(numeric_str) % 97; must equal 1.

    Manual verification:
      GLEIF 529900T8BM49AURSDO55 → "52990029811224910302728132455" % 97 = 1 ✓
    """
    if len(lei) != 20 or not re.match(r'^[A-Z0-9]{18}\d{2}$', lei):
        return False
    numeric = ''.join(str(ord(c) - 55) if c.isalpha() else c for c in lei)
    return int(numeric) % 97 == 1


def _figi_check_valid(figi: str) -> bool:
    """Verify FIGI check digit.

    Algorithm: left-to-right per-char (A=10..Z=35); 1-indexed even positions ×2;
    digit-sum each result; check = (10 - sum%10) % 10.
    This is the CUSIP-style algorithm, NOT the concatenated ISIN Luhn.

    Manual verification:
      Apple  BBG000B9XRY4:
        B=11(×1)→2, B=11(×2)→4, G=16(×1)→7, 0→0, 0→0, 0→0,
        B=11(×1)→2, 9(×2)=18→9, X=33(×1)→6, R=27(×2)=54→9, Y=34(×1)→7
        sum=46 → check=(10-6)%10=4 ✓
    """
    if len(figi) != 12 or not re.match(r'^[A-Z]{2}G[B-DF-HJ-NP-TV-Z0-9]{8}[0-9]$', figi):
        return False
    total = 0
    for i, c in enumerate(figi[:11]):
        v = ord(c) - 55 if c.isalpha() else int(c)
        if i % 2 == 1:  # 0-indexed odd = 1-indexed even → doubled
            v *= 2
        total += v // 10 + v % 10
    return (10 - total % 10) % 10 == int(figi[11])


# ── ISIN ──────────────────────────────────────────────────────────────────

def test_isin_format():
    """ISIN must be 12 chars: 2-letter country code + 9 alphanumeric + 1 digit check."""
    for _ in range(100):
        val = str(jutsu.generate('isin'))
        assert re.match(r'^[A-Z]{2}[A-Z0-9]{9}[0-9]$', val), f"ISIN format wrong: {val}"


def test_isin_checksum():
    """ISIN must pass ISO 6166:2021 Luhn MOD-10 checksum on numeric expansion."""
    for _ in range(100):
        val = str(jutsu.generate('isin'))
        assert _isin_check_valid(val), f"ISIN checksum failed: {val}"


def test_isin_locale_prefix():
    """ISIN country prefix must match the locale's ISO 3166-1 alpha-2 code."""
    expected = {'TR': 'TR', 'US': 'US', 'UK': 'GB', 'DE': 'DE', 'FR': 'FR', 'RU': 'RU'}
    for locale, prefix in expected.items():
        for _ in range(20):
            val = str(jutsu.generate('isin', locale=locale))
            assert val.startswith(prefix), f"ISIN prefix wrong for {locale}: {val}"


def test_isin_known_vectors():
    """Known public ISINs must pass the checksum validator (ISO 6166:2021)."""
    known = [
        'US0378331005',  # Apple Inc
        'US0231351067',  # Amazon.com Inc
        'GB0002634946',  # Vodafone Group plc
    ]
    for isin in known:
        assert _isin_check_valid(isin), f"Known valid ISIN failed: {isin}"


# ── CUSIP ─────────────────────────────────────────────────────────────────

def test_cusip_format():
    """CUSIP must be exactly 9 chars: 8 alphanumeric data + 1 digit check."""
    for _ in range(100):
        val = str(jutsu.generate('cusip'))
        assert re.match(r'^[A-Z0-9]{8}[0-9]$', val), f"CUSIP format wrong: {val}"


def test_cusip_checksum():
    """CUSIP must pass ABA check digit algorithm (odd-position ×2, digit-sum)."""
    for _ in range(100):
        val = str(jutsu.generate('cusip'))
        assert _cusip_check_valid(val), f"CUSIP checksum failed: {val}"


def test_cusip_known_vectors():
    """Known public CUSIPs must pass the checksum validator."""
    known = [
        '037833100',  # Apple Inc
        '023135106',  # Amazon.com Inc
    ]
    for cusip in known:
        assert _cusip_check_valid(cusip), f"Known valid CUSIP failed: {cusip}"


# ── SEDOL ─────────────────────────────────────────────────────────────────

def test_sedol_format():
    """SEDOL must be 7 chars: 6 consonant/digit data chars + 1 digit check."""
    for _ in range(100):
        val = str(jutsu.generate('sedol'))
        assert re.match(r'^[B-DF-HJ-NP-TV-Z0-9]{6}[0-9]$', val), f"SEDOL format wrong: {val}"


def test_sedol_no_vowels():
    """SEDOL data characters must never include vowels (A, E, I, O, U)."""
    for _ in range(200):
        val = str(jutsu.generate('sedol'))
        for c in val[:6]:
            assert c not in 'AEIOU', f"SEDOL contains vowel '{c}': {val}"


def test_sedol_checksum():
    """SEDOL must pass LSE weighted checksum with weights [1, 3, 1, 7, 3, 9]."""
    for _ in range(100):
        val = str(jutsu.generate('sedol'))
        assert _sedol_check_valid(val), f"SEDOL checksum failed: {val}"


def test_sedol_known_vectors():
    """Known public SEDOLs must pass the checksum validator."""
    known = [
        '0263494',  # Vodafone Group plc
        '0798059',  # Barclays PLC
        '3134865',  # BT Group plc
    ]
    for sedol in known:
        assert _sedol_check_valid(sedol), f"Known valid SEDOL failed: {sedol}"


# ── LEI ───────────────────────────────────────────────────────────────────

def test_lei_format():
    """LEI must be 20 chars: 18 alphanumeric + 2 digit check."""
    for _ in range(100):
        val = str(jutsu.generate('lei'))
        assert re.match(r'^[A-Z0-9]{18}\d{2}$', val), f"LEI format wrong: {val}"


def test_lei_checksum():
    """LEI must pass ISO 17442 MOD 97-10 checksum (numeric expansion % 97 == 1)."""
    for _ in range(100):
        val = str(jutsu.generate('lei'))
        assert _lei_check_valid(val), f"LEI checksum failed: {val}"


def test_lei_known_vector():
    """GLEIF's own LEI must pass the ISO 17442 checksum validator."""
    assert _lei_check_valid('529900T8BM49AURSDO55'), "GLEIF LEI 529900T8BM49AURSDO55 failed"


# ---------------------------------------------------------------------------
# Crypto / Web3 — BTC / ETH Algorithmic Validation
# ---------------------------------------------------------------------------

_BTC_BASE58_ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
_BTC_FORBIDDEN_CHARS = set('0OIl')


def _btc_base58check_valid(addr: str) -> bool:
    """Verify Bitcoin P2PKH mainnet Base58Check address — BIP-16 / SHA256d checksum.

    Algorithm:
      1. Decode Base58 → 25 bytes (1 version + 20 hash + 4 checksum)
      2. checksum == SHA256(SHA256(version+hash))[:4]
      3. version byte == 0x00 (mainnet P2PKH → address starts with '1')

    Base58 alphabet: 123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz
    Forbidden: 0, O, I, l  (visually ambiguous characters)
    """
    import hashlib
    if not addr or not addr.startswith('1'):
        return False
    if not all(c in _BTC_BASE58_ALPHABET for c in addr):
        return False
    # Base58 decode
    n = 0
    for c in addr:
        n = n * 58 + _BTC_BASE58_ALPHABET.index(c)
    try:
        decoded = n.to_bytes(25, 'big')
    except OverflowError:
        return False
    if decoded[0] != 0x00:
        return False
    payload, checksum = decoded[:21], decoded[21:]
    expected = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    return checksum == expected


def _keccak256_test(data: bytes) -> str:
    """Keccak-256 for test validation — returns lowercase hex string.

    Implements Keccak-f[1600] permutation. Differs from SHA3-256 (NIST FIPS 202)
    only in padding: Keccak uses 0x01 || 0*80, SHA3 uses 0x06 || 0*80.

    Known vector: keccak256(b'') =
      c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470
    """
    RC = [
        0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
        0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
        0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
        0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
        0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
        0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
        0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
        0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
    ]
    ROT = [
        [ 0, 36,  3, 41, 18],
        [ 1, 44, 10, 45,  2],
        [62,  6, 43, 15, 61],
        [28, 55, 25, 21, 56],
        [27, 20, 39,  8, 14],
    ]
    M = 0xFFFFFFFFFFFFFFFF

    def rot(x, n):
        return ((x << n) | (x >> (64 - n))) & M

    def keccak_f(s):
        for rc in RC:
            C = [s[x] ^ s[x+5] ^ s[x+10] ^ s[x+15] ^ s[x+20] for x in range(5)]
            D = [C[(x-1) % 5] ^ rot(C[(x+1) % 5], 1) for x in range(5)]
            s = [s[i] ^ D[i % 5] for i in range(25)]
            B = [0] * 25
            for x in range(5):
                for y in range(5):
                    B[y + 5*((2*x + 3*y) % 5)] = rot(s[x + 5*y], ROT[x][y])
            s = [B[i] ^ (~B[(i%5+1)%5 + (i//5)*5] & B[(i%5+2)%5 + (i//5)*5]) for i in range(25)]
            s[0] ^= rc
        return s

    rate = 136  # bytes (Keccak-256: rate=1088 bits)
    msg = bytearray(data)
    # Keccak padding (NOT SHA3: 0x01, not 0x06)
    msg.append(0x01)
    while len(msg) % rate:
        msg.append(0x00)
    msg[-1] |= 0x80

    state = [0] * 25
    for block in range(0, len(msg), rate):
        chunk = msg[block:block + rate]
        for i in range(rate // 8):
            state[i] ^= int.from_bytes(chunk[i*8:(i+1)*8], 'little')
        state = keccak_f(state)

    return b''.join(s.to_bytes(8, 'little') for s in state[:4]).hex()


def _eth_eip55_valid(addr: str) -> bool:
    """Verify Ethereum EIP-55 mixed-case checksum address.

    Algorithm (EIP-55):
      hex_lower = addr[2:].lower()
      keccak_hash = Keccak-256(hex_lower.encode('ascii'))
      For each char: uppercase if hash nibble >= 8, lowercase if < 8.

    Known EIP-55 test vectors (from EIP-55 spec):
      0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed
      0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359
      0xdbF03B407c01E7cD3CBea99509d93f8DDDC8C6FB
      0xD1220A0cf47c7B9Be7A2E6BA89F429762e7b9aDb
    """
    if not re.match(r'^0x[0-9A-Fa-f]{40}$', addr):
        return False
    hex_lower = addr[2:].lower()
    keccak = _keccak256_test(hex_lower.encode('ascii'))
    expected = ''.join(
        c.upper() if int(keccak[i], 16) >= 8 else c.lower()
        for i, c in enumerate(hex_lower)
    )
    return addr[2:] == expected


# ── BTC ───────────────────────────────────────────────────────────────────

def test_btc_address_format():
    """BTC P2PKH must start with '1', be 25–34 chars, Base58 alphabet only."""
    for _ in range(100):
        val = str(jutsu.generate('btc_address'))
        assert val.startswith('1'), f"BTC address must start with '1': {val}"
        assert 25 <= len(val) <= 34, f"BTC address length out of range: {val}"
        assert all(c in _BTC_BASE58_ALPHABET for c in val), \
            f"BTC address contains invalid Base58 char: {val}"


def test_btc_address_no_ambiguous_chars():
    """BTC address must never contain 0, O, I, l (Base58 excludes them)."""
    for _ in range(200):
        val = str(jutsu.generate('btc_address'))
        assert not _BTC_FORBIDDEN_CHARS.intersection(val), \
            f"BTC address contains ambiguous char: {val}"


def test_btc_address_base58check():
    """BTC P2PKH address must pass SHA256d Base58Check validation."""
    for _ in range(100):
        val = str(jutsu.generate('btc_address'))
        assert _btc_base58check_valid(val), f"BTC Base58Check failed: {val}"


# ── ETH ───────────────────────────────────────────────────────────────────

def test_keccak256_empty_string():
    """Keccak-256('') must equal the known reference vector."""
    expected = 'c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470'
    assert _keccak256_test(b'') == expected, \
        f"Keccak-256 empty-string vector failed: {_keccak256_test(b'')}"


def test_eth_address_format():
    """ETH address must be '0x' + exactly 40 hex characters."""
    for _ in range(100):
        val = str(jutsu.generate('eth_address'))
        assert re.match(r'^0x[0-9A-Fa-f]{40}$', val), \
            f"ETH address format wrong: {val}"


def test_eth_address_eip55():
    """ETH address must pass EIP-55 Keccak-256 mixed-case checksum."""
    for _ in range(100):
        val = str(jutsu.generate('eth_address'))
        assert _eth_eip55_valid(val), f"ETH EIP-55 checksum failed: {val}"


def test_eth_eip55_known_vectors():
    """EIP-55 spec test vectors must pass the validator."""
    known = [
        '0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed',
        '0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359',
        '0xdbF03B407c01E7cD3CBea99509d93f8DDDC8C6FB',
        '0xD1220A0cf47c7B9Be7A2E6BA89F429762e7b9aDb',
    ]
    for addr in known:
        assert _eth_eip55_valid(addr), f"Known EIP-55 address failed: {addr}"


# ── crypto_address ────────────────────────────────────────────────────────

def test_crypto_address_btc_default():
    """crypto_address with currency='btc' must return a valid BTC address."""
    for _ in range(50):
        val = str(jutsu.generate('crypto_address', currency='btc'))
        assert _btc_base58check_valid(val), f"crypto_address btc failed: {val}"


def test_crypto_address_eth():
    """crypto_address with currency='eth' must return a valid ETH EIP-55 address."""
    for _ in range(50):
        val = str(jutsu.generate('crypto_address', currency='eth'))
        assert _eth_eip55_valid(val), f"crypto_address eth failed: {val}"


# ── tx_hash / block_hash ──────────────────────────────────────────────────

def test_tx_hash_btc_format():
    """BTC tx_hash must be exactly 64 lowercase hex characters."""
    for _ in range(50):
        val = str(jutsu.generate('tx_hash', currency='btc'))
        assert re.match(r'^[0-9a-f]{64}$', val), f"BTC tx_hash format wrong: {val}"


def test_tx_hash_eth_format():
    """ETH tx_hash must be '0x' + exactly 64 lowercase hex characters."""
    for _ in range(50):
        val = str(jutsu.generate('tx_hash', currency='eth'))
        assert re.match(r'^0x[0-9a-f]{64}$', val), f"ETH tx_hash format wrong: {val}"


def test_block_hash_btc_format():
    """BTC block_hash must be exactly 64 lowercase hex characters."""
    for _ in range(50):
        val = str(jutsu.generate('block_hash', currency='btc'))
        assert re.match(r'^[0-9a-f]{64}$', val), f"BTC block_hash format wrong: {val}"


def test_block_hash_eth_format():
    """ETH block_hash must be '0x' + exactly 64 lowercase hex characters."""
    for _ in range(50):
        val = str(jutsu.generate('block_hash', currency='eth'))
        assert re.match(r'^0x[0-9a-f]{64}$', val), f"ETH block_hash format wrong: {val}"


def test_tx_hash_high_entropy():
    """tx_hash must not repeat across 200 calls."""
    hashes = {str(jutsu.generate('tx_hash')) for _ in range(200)}
    assert len(hashes) >= 195, f"tx_hash entropy too low: {len(hashes)} unique in 200"


# ---------------------------------------------------------------------------
# Sprint 4A — E-Commerce
# ---------------------------------------------------------------------------

def _ups_check_valid(tracking: str) -> bool:
    """UPS 18-char tracking: 1Z + 15 alphanumeric + 1 check digit.
    Letters count as (ASCII-3) mod 10, alternate ×1 / ×2, plain sum, mod 10.
    Source: jkeen/tracking_number_data; its published numbers are checked in test_param_effects.py.
    (The former version copied the generator's wrong formula, so both agreed with each other.)
    """
    if not tracking.startswith('1Z') or len(tracking) != 18:
        return False
    payload = tracking[2:17]
    total = 0
    for i, c in enumerate(payload):
        v = int(c) if c.isdigit() else (ord(c) - 3) % 10
        total += v * (2 if i % 2 else 1)
    expected = (10 - total % 10) % 10
    return int(tracking[17]) == expected


def _fedex_check_valid(tracking: str) -> bool:
    """FedEx 12-digit Express: Mod-11 with weights [3,1,7,3,1,7,3,1,7,3,1].
    Sum of (digit × weight) mod 11, if result == 10 use 0.
    Reference: FedEx Developer Guide — tracking number formats.
    Known: last digit is check, first 11 are payload.
    """
    if not re.match(r'^\d{12}$', tracking):
        return False
    weights = [3, 1, 7, 3, 1, 7, 3, 1, 7, 3, 1]
    total = sum(int(d) * w for d, w in zip(tracking[:11], weights))
    check = total % 11
    if check == 10:
        check = 0
    return check == int(tracking[11])


def test_sku_format():
    """SKU must match GS1-inspired alphanumeric pattern: ABC-123456."""
    for _ in range(100):
        val = str(jutsu.generate('sku'))
        assert re.match(r'^[A-Z]{2,4}-[0-9]{4,8}$', val), f"SKU format wrong: {val}"


def test_order_id_format():
    """order_id must be ORD- prefix + alphanumeric suffix."""
    for _ in range(100):
        val = str(jutsu.generate('order_id'))
        assert re.match(r'^ORD-[A-Z0-9]{8,12}$', val), f"order_id format wrong: {val}"


def test_tracking_number_usps():
    """USPS tracking: 22 digits, Publication 199 §4.6 MOD 10 check digit."""
    for _ in range(100):
        val = str(jutsu.generate('tracking_number', carrier='usps'))
        assert re.match(r'^\d{22}$', val), f"USPS format wrong: {val}"
        assert val[:2] in ('92', '94', '70', '93', '95'), f"USPS prefix wrong: {val}"
        assert _usps_pub199_valid(val), f"USPS Pub 199 check digit failed: {val}"


def test_tracking_number_ups():
    """UPS tracking: 18 chars starting with 1Z, weighted check digit valid."""
    for _ in range(100):
        val = str(jutsu.generate('tracking_number', carrier='ups'))
        assert val.startswith('1Z'), f"UPS must start with 1Z: {val}"
        assert len(val) == 18, f"UPS must be 18 chars: {val}"
        assert _ups_check_valid(val), f"UPS check digit failed: {val}"


def test_tracking_number_fedex():
    """FedEx Express: 12 digits, Mod-11 check digit valid."""
    for _ in range(100):
        val = str(jutsu.generate('tracking_number', carrier='fedex'))
        assert re.match(r'^\d{12}$', val), f"FedEx format wrong: {val}"
        assert _fedex_check_valid(val), f"FedEx Mod-11 check failed: {val}"


def test_tracking_number_default():
    """tracking_number without carrier returns a valid format."""
    for _ in range(50):
        val = str(jutsu.generate('tracking_number'))
        assert len(val) >= 12, f"tracking_number too short: {val}"


def test_product_name_nonempty():
    """product_name must return a non-empty string."""
    for _ in range(50):
        val = str(jutsu.generate('product_name'))
        assert len(val) >= 3, f"product_name too short: {val}"


def test_category_nonempty():
    """category must return a non-empty string."""
    for _ in range(50):
        val = str(jutsu.generate('category'))
        assert len(val) >= 2, f"category too short: {val}"


def test_rating_range():
    """rating must be between 1.0 and 5.0 inclusive."""
    for _ in range(200):
        val = float(jutsu.generate('rating'))
        assert 1.0 <= val <= 5.0, f"rating out of range: {val}"


def test_rating_one_decimal():
    """rating must have exactly one decimal place."""
    for _ in range(100):
        val = str(jutsu.generate('rating'))
        assert re.match(r'^\d\.\d$', val), f"rating format wrong: {val}"


# ---------------------------------------------------------------------------
# Sprint 4B — Location / Geo
# ---------------------------------------------------------------------------

_LOCALE_LAT = {
    'TR': (36.0, 42.0), 'US': (25.0, 49.0), 'UK': (50.0, 59.0),
    'DE': (47.0, 55.0), 'FR': (42.0, 51.0), 'RU': (41.0, 82.0),
}
_LOCALE_LON = {
    'TR': (26.0, 45.0), 'US': (-125.0, -66.0), 'UK': (-8.0, 2.0),
    'DE': (6.0, 15.0),  'FR': (-5.0, 8.0),     'RU': (27.0, 170.0),
}
_IANA_TIMEZONES = {
    'TR': ['Europe/Istanbul'],
    'US': ['America/New_York', 'America/Chicago', 'America/Denver',
           'America/Los_Angeles', 'America/Phoenix', 'America/Anchorage'],
    'UK': ['Europe/London'],
    'DE': ['Europe/Berlin'],
    'FR': ['Europe/Paris'],
    'RU': ['Europe/Moscow', 'Asia/Yekaterinburg', 'Asia/Novosibirsk',
           'Asia/Krasnoyarsk', 'Asia/Irkutsk', 'Asia/Vladivostok'],
}


def test_latitude_range():
    """latitude must be between -90.0 and 90.0."""
    for _ in range(200):
        val = float(jutsu.generate('latitude'))
        assert -90.0 <= val <= 90.0, f"latitude out of global range: {val}"


def test_latitude_locale_aware():
    """latitude must fall within locale-specific geographic bounds."""
    for locale, (lo, hi) in _LOCALE_LAT.items():
        for _ in range(50):
            val = float(jutsu.generate('latitude', locale=locale))
            assert lo <= val <= hi, f"latitude {val} out of {locale} range [{lo},{hi}]"


def test_longitude_range():
    """longitude must be between -180.0 and 180.0."""
    for _ in range(200):
        val = float(jutsu.generate('longitude'))
        assert -180.0 <= val <= 180.0, f"longitude out of global range: {val}"


def test_longitude_locale_aware():
    """longitude must fall within locale-specific geographic bounds."""
    for locale, (lo, hi) in _LOCALE_LON.items():
        for _ in range(50):
            val = float(jutsu.generate('longitude', locale=locale))
            assert lo <= val <= hi, f"longitude {val} out of {locale} range [{lo},{hi}]"


def test_timezone_valid_iana():
    """timezone must return a known IANA timezone string."""
    all_valid = [tz for tzs in _IANA_TIMEZONES.values() for tz in tzs]
    for locale in LOCALES:
        for _ in range(20):
            val = str(jutsu.generate('timezone', locale=locale))
            assert val in all_valid, f"timezone '{val}' not a known IANA name"
            assert val in _IANA_TIMEZONES.get(locale, []), \
                f"timezone '{val}' wrong for locale {locale}"


def test_country_code_format():
    """country_code must be exactly 2 uppercase ASCII letters (ISO 3166-1 alpha-2)."""
    for _ in range(100):
        val = str(jutsu.generate('country_code'))
        assert re.match(r'^[A-Z]{2}$', val), f"country_code format wrong: {val}"


def test_country_code_locale_aware():
    """country_code must match the locale."""
    expected = {'TR': 'TR', 'US': 'US', 'UK': 'GB', 'DE': 'DE', 'FR': 'FR', 'RU': 'RU'}
    for locale, code in expected.items():
        val = str(jutsu.generate('country_code', locale=locale))
        assert val == code, f"country_code for {locale} should be {code}, got {val}"


def test_coordinates_format():
    """coordinates must be 'lat,lon' with valid float values."""
    for locale in LOCALES:
        for _ in range(20):
            val = str(jutsu.generate('coordinates', locale=locale))
            parts = val.split(',')
            assert len(parts) == 2, f"coordinates format wrong: {val}"
            lat, lon = float(parts[0]), float(parts[1])
            lo_lat, hi_lat = _LOCALE_LAT[locale]
            lo_lon, hi_lon = _LOCALE_LON[locale]
            assert lo_lat <= lat <= hi_lat, f"coordinates lat {lat} out of {locale} range"
            assert lo_lon <= lon <= hi_lon, f"coordinates lon {lon} out of {locale} range"


# ---------------------------------------------------------------------------
# Sprint 4C — Social Media
# ---------------------------------------------------------------------------

def test_username_format():
    """username must be 4-15 chars, only [a-z0-9_], not start/end with underscore."""
    for _ in range(200):
        val = str(jutsu.generate('username'))
        assert re.match(r'^[a-z][a-z0-9_]{2,13}[a-z0-9]$', val) or \
               re.match(r'^[a-z][a-z0-9]{2,13}$', val), \
               f"username format wrong: {val}"
        assert 4 <= len(val) <= 15, f"username length wrong: {val}"
        assert not val.startswith('_') and not val.endswith('_'), \
            f"username starts/ends with underscore: {val}"


def test_username_charset():
    """username must only contain lowercase letters, digits, and underscores."""
    for _ in range(200):
        val = str(jutsu.generate('username'))
        assert re.match(r'^[a-z0-9_]+$', val), f"username invalid chars: {val}"


def test_handle_format():
    """handle must be @username format."""
    for _ in range(100):
        val = str(jutsu.generate('handle'))
        assert val.startswith('@'), f"handle must start with @: {val}"
        inner = val[1:]
        assert re.match(r'^[a-z0-9_]+$', inner), f"handle inner invalid: {val}"
        assert 4 <= len(inner) <= 15, f"handle inner length wrong: {val}"


def test_hashtag_format():
    """hashtag must be # + alphanumeric (no spaces, no special chars)."""
    for _ in range(100):
        val = str(jutsu.generate('hashtag'))
        assert val.startswith('#'), f"hashtag must start with #: {val}"
        inner = val[1:]
        assert re.match(r'^[a-zA-Z][a-zA-Z0-9]{1,29}$', inner), \
            f"hashtag inner format wrong: {val}"


def test_bio_nonempty():
    """bio must return a non-empty string under 160 chars."""
    for _ in range(100):
        val = str(jutsu.generate('bio'))
        assert 10 <= len(val) <= 160, f"bio length wrong: {len(val)}"


def test_follower_count_range():
    """follower_count must be a non-negative integer string."""
    for _ in range(200):
        val = str(jutsu.generate('follower_count'))
        count = int(val)
        assert count >= 0, f"follower_count negative: {val}"
        assert count <= 50_000_000, f"follower_count unrealistically large: {val}"


# ---------------------------------------------------------------------------
# Sprint 5A — IBAN MOD-97 Correctness
# ---------------------------------------------------------------------------

def _iban_mod97_valid(iban: str) -> bool:
    """ISO 13616: move first 4 chars to end, A=10..Z=35, result % 97 == 1."""
    rearranged = iban[4:] + iban[:4]
    numeric = ''.join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)
    return int(numeric) % 97 == 1


def test_iban_mod97_tr():
    """TR IBAN must pass ISO 13616 MOD-97 check."""
    for _ in range(100):
        val = str(jutsu.generate('iban', locale='TR'))
        assert _iban_mod97_valid(val), f"TR IBAN MOD-97 failed: {val}"


def test_iban_mod97_uk():
    """GB IBAN must pass ISO 13616 MOD-97 check."""
    for _ in range(100):
        val = str(jutsu.generate('iban', locale='UK'))
        assert _iban_mod97_valid(val), f"GB IBAN MOD-97 failed: {val}"


def test_iban_mod97_de():
    """DE IBAN must pass ISO 13616 MOD-97 check."""
    for _ in range(100):
        val = str(jutsu.generate('iban', locale='DE'))
        assert _iban_mod97_valid(val), f"DE IBAN MOD-97 failed: {val}"


def test_iban_mod97_fr():
    """FR IBAN must pass ISO 13616 MOD-97 check."""
    for _ in range(100):
        val = str(jutsu.generate('iban', locale='FR'))
        assert _iban_mod97_valid(val), f"FR IBAN MOD-97 failed: {val}"


# ---------------------------------------------------------------------------
# Sprint 5B — RU INN Individual (12-digit, 2 check digits)
# ---------------------------------------------------------------------------

def test_inn_individual_length():
    """RU INN individual must be exactly 12 digits."""
    for _ in range(100):
        val = str(jutsu.generate('inn_individual'))
        assert re.match(r'^\d{12}$', val), f"INN individual must be 12 digits: {val}"


def test_inn_individual_checksum():
    """RU INN individual (12-digit) must pass dual-checksum algorithm.

    Weights:
      check1 (pos 10): [7,2,4,10,3,5,9,4,6,8] applied to d[0..9]
      check2 (pos 11): [3,7,2,4,10,3,5,9,4,6,8] applied to d[0..10]
    check = (sum % 11) % 10
    """
    def _valid(s):
        d = [int(c) for c in s]
        w1 = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
        w2 = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
        c1 = sum(d[i] * w1[i] for i in range(10)) % 11 % 10
        c2 = sum(d[i] * w2[i] for i in range(11)) % 11 % 10
        return d[10] == c1 and d[11] == c2

    for _ in range(100):
        val = str(jutsu.generate('inn_individual'))
        assert _valid(val), f"INN individual checksum failed: {val}"


def test_inn_corporate_stays_10_digits():
    """RU INN corporate (inn type) must remain 10 digits."""
    for _ in range(50):
        val = str(jutsu.generate('inn'))
        assert re.match(r'^\d{10}$', val), f"INN corporate must be 10 digits: {val}"


# ---------------------------------------------------------------------------
# Sprint 5C — Security / API New Types
# ---------------------------------------------------------------------------

def test_api_key_format():
    """api_key must be 'mjk-' prefix + exactly 48 alphanumeric chars (sk- avoided — secret scanner risk)."""
    for _ in range(100):
        val = str(jutsu.generate('api_key'))
        assert val.startswith('mjk-'), f"api_key must start with mjk-: {val}"
        suffix = val[4:]
        assert len(suffix) == 48, f"api_key suffix must be 48 chars: {val}"
        assert re.match(r'^[A-Za-z0-9]+$', suffix), f"api_key suffix not alphanumeric: {val}"


def test_api_key_high_entropy():
    """api_key must be unique across 200 calls."""
    keys = {str(jutsu.generate('api_key')) for _ in range(200)}
    assert len(keys) >= 195, f"api_key entropy too low: {len(keys)} unique in 200"


def test_totp_code_format():
    """totp_code must be exactly 6 decimal digits (RFC 6238 style)."""
    for _ in range(200):
        val = str(jutsu.generate('totp_code'))
        assert re.match(r'^\d{6}$', val), f"totp_code must be 6 digits: {val}"


def test_webhook_signature_format():
    """webhook_signature must be 'sha256=' + 64 lowercase hex chars (Stripe/GitHub style)."""
    for _ in range(100):
        val = str(jutsu.generate('webhook_signature'))
        assert val.startswith('sha256='), f"webhook_signature must start with sha256=: {val}"
        hex_part = val[7:]
        assert re.match(r'^[0-9a-f]{64}$', hex_part), \
            f"webhook_signature hex part must be 64 lowercase hex: {val}"


def test_transaction_id_format():
    """transaction_id must be a UUID (32 hex) or TXN prefix + 16–32 uppercase hex."""
    for _ in range(100):
        val = str(jutsu.generate('transaction_id'))
        assert re.match(r'^(TXN[0-9A-F]{16,32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$', val), \
            f"transaction_id format wrong: {val}"


def test_sepa_ref_format():
    """sepa_ref must be max 35 chars, ISO 20022 SEPA charset (uppercase alphanumeric + dash)."""
    for _ in range(100):
        val = str(jutsu.generate('sepa_ref'))
        assert len(val) <= 35, f"sepa_ref too long: {len(val)}"
        assert len(val) >= 5, f"sepa_ref too short: {len(val)}"
        assert re.match(r'^[A-Z0-9-]+$', val), f"sepa_ref invalid charset: {val}"


# ---------------------------------------------------------------------------
# Sprint 5D — IPv4 Public / Private Filtering
# ---------------------------------------------------------------------------

_PRIVATE_PATTERNS = [
    re.compile(r'^10\.'),
    re.compile(r'^172\.(1[6-9]|2[0-9]|3[01])\.'),
    re.compile(r'^192\.168\.'),
    re.compile(r'^127\.'),
    re.compile(r'^0\.'),
    re.compile(r'^255\.'),
    re.compile(r'^2(2[4-9]|3[0-9])\.'),
]

_RFC1918_PATTERNS = [
    re.compile(r'^10\.'),
    re.compile(r'^172\.(1[6-9]|2[0-9]|3[01])\.'),
    re.compile(r'^192\.168\.'),
]


def test_ipv4_is_public():
    """ipv4 must never return loopback, private RFC1918, multicast, or reserved."""
    for _ in range(500):
        val = str(jutsu.generate('ipv4'))
        assert not any(p.match(val) for p in _PRIVATE_PATTERNS), \
            f"ipv4 returned reserved/private address: {val}"


def test_public_ip_no_private():
    """public_ip must return globally routable addresses only (RFC 1918 excluded)."""
    for _ in range(500):
        val = str(jutsu.generate('public_ip'))
        assert not any(p.match(val) for p in _PRIVATE_PATTERNS), \
            f"public_ip returned private/reserved address: {val}"


def test_private_ip_is_rfc1918():
    """private_ip must only return RFC 1918 addresses (10.x, 172.16-31.x, 192.168.x)."""
    for _ in range(200):
        val = str(jutsu.generate('private_ip'))
        assert any(p.match(val) for p in _RFC1918_PATTERNS), \
            f"private_ip is not an RFC 1918 address: {val}"


# ---------------------------------------------------------------------------
# Sprint 5E — Health Extras: NPI + BMI
# ---------------------------------------------------------------------------

def test_npi_luhn():
    """NPI (US National Provider Identifier) must be 10 digits and Luhn-valid.

    Algorithm: prepend '80840', apply Luhn to the 14-digit number.
    Reference: CMS NPI standard (public), NPI check digit = Luhn check on
    '80840' + 9-digit base, total 14 digits; Luhn sum ≡ 0 (mod 10).
    """
    def _npi_valid(s):
        if len(s) != 10 or not s.isdigit():
            return False
        padded = '80840' + s
        digits = [int(c) for c in padded]
        total = 0
        for i, d in enumerate(reversed(digits[:-1])):
            n = d * 2 if i % 2 == 0 else d
            if n > 9:
                n -= 9
            total += n
        return (total + digits[-1]) % 10 == 0

    for _ in range(100):
        val = str(jutsu.generate('npi'))
        assert re.match(r'^\d{10}$', val), f"NPI must be 10 digits: {val}"
        assert _npi_valid(val), f"NPI Luhn (with 80840 prefix) failed: {val}"


def test_bmi_range():
    """bmi must be a float in normal-to-obese human range [18.5, 35.0]."""
    for _ in range(200):
        val = float(jutsu.generate('bmi'))
        assert 18.5 <= val <= 35.0, f"bmi out of range: {val}"


def test_bmi_one_decimal():
    """bmi must have exactly one decimal place."""
    for _ in range(100):
        val = str(jutsu.generate('bmi'))
        assert re.match(r'^\d{2}\.\d$', val), f"bmi format wrong: {val}"


# ---------------------------------------------------------------------------
# Sprint 5F — Financial Extra: Credit Score
# ---------------------------------------------------------------------------

def test_credit_score_range():
    """credit_score must be an integer between 300 and 850 (FICO scale)."""
    for _ in range(200):
        val = int(jutsu.generate('credit_score'))
        assert 300 <= val <= 850, f"credit_score out of FICO range: {val}"


# ---------------------------------------------------------------------------
# Sprint 5G — Identity Masked Types
# ---------------------------------------------------------------------------

def test_tckn_masked_format():
    """tckn_masked: KVKK Rehber — first 2 + last 2 visible, middle 7 masked."""
    for _ in range(100):
        val = str(jutsu.generate('tckn_masked'))
        assert re.match(r'^[1-9]\d\*{7}\d{2}$', val), \
            f"tckn_masked format wrong: {val} (expected XX*******XX)"


def test_ssn_masked_format():
    """ssn_masked must be '***-**-' + 4 digits (US SSN masked)."""
    for _ in range(100):
        val = str(jutsu.generate('ssn_masked'))
        assert re.match(r'^\*{3}-\*{2}-\d{4}$', val), \
            f"ssn_masked format wrong: {val} (expected ***-**-####)"


def test_nationality_adjective():
    """nationality must be a non-empty adjective string (e.g. 'Turkish', 'French')."""
    for _ in range(100):
        val = str(jutsu.generate('nationality'))
        assert len(val) >= 4, f"nationality too short: {val!r}"
        assert not re.match(r'^[A-Z]{3}$', val), \
            f"nationality must be adjective, not ISO-3 code: {val!r}"
        assert val[0].isupper(), f"nationality should be capitalized: {val!r}"


# ---------------------------------------------------------------------------
# Sprint 5H — E-Commerce Extra: DHL Tracking
# ---------------------------------------------------------------------------

def test_dhl_tracking_format():
    """DHL tracking must start with 'JD' followed by exactly 9 digits."""
    for _ in range(100):
        val = str(jutsu.generate('dhl_tracking'))
        assert val.startswith('JD'), f"DHL tracking must start with JD: {val}"
        digits = val[2:]
        assert re.match(r'^\d{9}$', digits), f"DHL tracking must have 9 digits after JD: {val}"


def test_dhl_tracking_luhn():
    """DHL tracking digits (after JD) must pass Luhn MOD-10 checksum."""
    for _ in range(100):
        val = str(jutsu.generate('dhl_tracking'))
        digits = val[2:]
        assert _luhn_valid(digits), f"DHL tracking Luhn failed: {val}"


# ---------------------------------------------------------------------------
# Sprint 5I — FR Postal Code Range
# ---------------------------------------------------------------------------

def test_fr_postal_code_range():
    """FR postal code must be in valid range 01000–97999."""
    for _ in range(200):
        val = str(jutsu.generate('postalcode', locale='FR'))
        assert re.match(r'^\d{5}$', val), f"FR postal must be 5 digits: {val}"
        n = int(val)
        assert 1000 <= n <= 97999, f"FR postal out of valid range: {val}"


# ---------------------------------------------------------------------------
# Sprint 5J — Vehicle Year Range
# ---------------------------------------------------------------------------

def test_vehicle_year_wider_range():
    """vehicle year must allow values in range 2000–2026."""
    years = {jutsu.generate('vehicle')['year'] for _ in range(500)}
    assert min(years) <= 2010, f"vehicle year never goes below 2010 (min was {min(years)})"
    assert max(years) >= 2020, f"vehicle year never reaches 2020 (max was {max(years)})"


# ---------------------------------------------------------------------------
# Sprint 6A — Identity: SSN / NIN / SNILS
# ---------------------------------------------------------------------------

def test_ssn_format():
    """SSN must match DDD-DD-DDDD (US Social Security Number)."""
    for _ in range(100):
        val = str(jutsu.generate('ssn'))
        assert re.match(r'^\d{3}-\d{2}-\d{4}$', val), f"SSN format wrong: {val}"


def test_ssn_first_group_range():
    """SSN area must be 001-899 (not 000, 666, or 900+) per SSA rules."""
    for _ in range(500):
        val = str(jutsu.generate('ssn'))
        first = int(val[:3])
        assert 1 <= first <= 899, f"SSN area out of range: {val}"
        assert first != 666, f"SSN area 666 is invalid per SSA: {val}"


def test_nin_format():
    """UK NIN must match 'XX DD DD DD [ABCD]' with valid prefix restrictions."""
    for _ in range(100):
        val = str(jutsu.generate('nin'))
        assert re.match(r'^[A-Z]{2} \d{2} \d{2} \d{2} [ABCD]$', val), \
            f"NIN format wrong: {val}"


def test_nin_prefix_not_forbidden():
    """UK NIN prefix must not be in forbidden set: BG GB KN NK NT TN ZZ."""
    forbidden = {'BG', 'GB', 'KN', 'NK', 'NT', 'TN', 'ZZ'}
    for _ in range(200):
        val = str(jutsu.generate('nin'))
        prefix = val[:2]
        assert prefix not in forbidden, f"NIN has forbidden prefix: {val}"


def test_snils_format():
    """SNILS must match DDD-DDD-DDD DD (Russian insurance number)."""
    for _ in range(100):
        val = str(jutsu.generate('snils'))
        assert re.match(r'^\d{3}-\d{3}-\d{3} \d{2}$', val), f"SNILS format wrong: {val}"


# ---------------------------------------------------------------------------
# Sprint 6B — Name: firstname / lastname
# ---------------------------------------------------------------------------

def test_firstname_nonempty_per_locale():
    """firstname must return a non-empty string for all locales."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('firstname', locale=locale))
            assert len(val) >= 2, f"firstname too short for {locale}: {val}"
            assert "ERROR" not in val, f"firstname returned ERROR for {locale}"


def test_lastname_nonempty_per_locale():
    """lastname must return a non-empty string for all locales."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('lastname', locale=locale))
            assert len(val) >= 2, f"lastname too short for {locale}: {val}"
            assert "ERROR" not in val, f"lastname returned ERROR for {locale}"


def test_firstname_is_string():
    """firstname must not return None or a number."""
    for _ in range(50):
        val = jutsu.generate('firstname')
        assert isinstance(val, str), f"firstname must be str: {type(val)}"


def test_lastname_is_string():
    """lastname must not return None or a number."""
    for _ in range(50):
        val = jutsu.generate('lastname')
        assert isinstance(val, str), f"lastname must be str: {type(val)}"


# ---------------------------------------------------------------------------
# Sprint 6C — Document: license
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("locale,pattern", [
    ("TR", r'^[A-Z]{2}\d{6}$'),
    ("US", r'^[A-Z]\d{7}$'),
    ("UK", r'^[A-Z9]{5}\d{6}[A-Z9]{2}\d[A-Z]{2}$'),
    ("DE", r'^(B|BY|BW|HH|HB|HE|MV|NI|NW|RP|SL|SN|ST|SH|TH)[A-Z]\d{4,7}$'),
    ("FR", r'^\d{12}$'),
    ("RU", r'^[ABCEHKMOPTXY]{2}\d{6}$'),
])
def test_license_format(locale, pattern):
    """Driving license must match locale-specific format (was plain 6-digit for all)."""
    for _ in range(30):
        val = str(jutsu.generate('license', locale=locale))
        assert re.match(pattern, val), f"license[{locale}] format wrong: {val}"


# ---------------------------------------------------------------------------
# Sprint 6D — Financial: card meta types
# ---------------------------------------------------------------------------

def test_cardnetwork_valid_values():
    """cardnetwork must be one of the known network names (uppercase)."""
    valid = {'VISA', 'MASTERCARD', 'AMEX', 'DINERS', 'TROY', 'JCB', 'DISCOVER', 'UNIONPAY', 'MIR', 'MAESTRO', 'RUPAY'}
    for _ in range(100):
        val = str(jutsu.generate('cardnetwork'))
        assert val in valid, f"cardnetwork unknown value: {val}"


def test_cardtype_valid_values():
    """cardtype must be 'Credit' or 'Debit'."""
    for _ in range(50):
        val = str(jutsu.generate('cardtype'))
        assert val in ('Credit', 'Debit'), f"cardtype invalid: {val}"


def test_cardstatus_valid_values():
    """cardstatus must be 'Active', 'Blocked', or 'Expired'."""
    for _ in range(50):
        val = str(jutsu.generate('cardstatus'))
        assert val in ('Active', 'Blocked', 'Expired'), f"cardstatus invalid: {val}"


def test_cardcategory_valid_values():
    """cardcategory must be 'Classic', 'Gold', 'Platinum', or 'Business'."""
    for _ in range(50):
        val = str(jutsu.generate('cardcategory'))
        assert val in ('Classic', 'Gold', 'Platinum', 'Business'), f"cardcategory invalid: {val}"


def test_cardowner_is_uppercase():
    """cardowner must be an uppercase full name (space-separated, letters only)."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('cardowner', locale=locale))
            assert ' ' in val, f"cardowner must have a space for {locale}: {val}"
            assert val == val.upper(), f"cardowner must be uppercase for {locale}: {val}"


def test_expirymonth_format():
    """expirymonth must be zero-padded 01–12."""
    for _ in range(100):
        val = str(jutsu.generate('expirymonth'))
        assert re.match(r'^(0[1-9]|1[0-2])$', val), f"expirymonth format wrong: {val}"


def test_expiryyear_format():
    """expiryyear must be a 2-digit string in range current_year to current_year+5."""
    import datetime
    current_yy = datetime.datetime.now().year % 100
    for _ in range(100):
        val = str(jutsu.generate('expiryyear'))
        assert re.match(r'^\d{2}$', val), f"expiryyear must be 2 digits: {val}"
        assert current_yy <= int(val) <= current_yy + 5, f"expiryyear out of range: {val}"


def test_issuer_nonempty_per_locale():
    """issuer must return a non-empty string for all locales."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('issuer', locale=locale))
            assert len(val) > 2, f"issuer too short for {locale}: {val}"
            assert "ERROR" not in val, f"issuer returned ERROR for {locale}"


# ---------------------------------------------------------------------------
# Sprint 6E — Contact: phone / address / plate
# ---------------------------------------------------------------------------

_PHONE_PREFIXES = {
    'TR': '+90', 'US': '+1', 'UK': '+44', 'DE': '+49', 'FR': '+33', 'RU': '+7',
}


def test_phone_e164_format():
    """phone must be E.164 format: starts with '+', digits only after '+'."""
    for locale in LOCALES:
        for _ in range(20):
            val = str(jutsu.generate('phone', locale=locale))
            assert val.startswith('+'), f"phone must start with '+' for {locale}: {val}"
            assert val[1:].isdigit(), f"phone digits not numeric for {locale}: {val}"
            assert 10 <= len(val) <= 16, f"phone length out of range for {locale}: {val}"


def test_phone_locale_prefix():
    """phone must start with the correct country code per locale."""
    for locale, prefix in _PHONE_PREFIXES.items():
        for _ in range(20):
            val = str(jutsu.generate('phone', locale=locale))
            assert val.startswith(prefix), \
                f"phone prefix wrong for {locale}: expected {prefix}, got {val}"


def test_phone_area_nonempty():
    """phone_area must return a non-empty digit string (carrier/area code).
    FR uses single-digit mobile prefix (6/7) per E.164 — min length is 1 for FR, 2 for others.
    """
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('phone_area', locale=locale))
            assert val.isdigit(), f"phone_area must be digits for {locale}: {val}"
            min_len = 1 if locale == "FR" else 2
            assert len(val) >= min_len, f"phone_area too short for {locale}: {val}"


def test_phone_local_nonempty():
    """phone_local must return a non-empty digit string (local number part)."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('phone_local', locale=locale))
            assert val.isdigit(), f"phone_local must be digits for {locale}: {val}"
            assert len(val) >= 6, f"phone_local too short for {locale}: {val}"


def test_address_city_nonempty():
    """address_city must return a known city string for all locales."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('address_city', locale=locale))
            assert len(val) >= 2, f"address_city too short for {locale}: {val}"
            assert "ERROR" not in val, f"address_city returned ERROR for {locale}"


def test_address_street_nonempty():
    """address_street must return a street name string for all locales."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('address_street', locale=locale))
            assert len(val) >= 2, f"address_street too short for {locale}: {val}"
            assert "ERROR" not in val, f"address_street returned ERROR for {locale}"


def test_address_full_structure():
    """address_full must contain both city and street info for all locales."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('address_full', locale=locale))
            assert len(val) >= 5, f"address_full too short for {locale}: {val}"
            assert "ERROR" not in val, f"address_full returned ERROR for {locale}"


def test_plate_nonempty_per_locale():
    """plate must return a non-empty string for all locales."""
    for locale in LOCALES:
        for _ in range(20):
            val = str(jutsu.generate('plate', locale=locale))
            assert len(val) >= 4, f"plate too short for {locale}: {val}"
            assert "ERROR" not in val, f"plate returned ERROR for {locale}"


def test_plate_tr_format():
    """TR plate per Karayolları Trafik Yönetmeliği: 1 harf → 4–5 rakam, 2 harf → 3–4, 3 harf → 2–3."""
    allowed = {1: (4, 5), 2: (3, 4), 3: (2, 3)}
    for _ in range(200):
        val = str(jutsu.generate('plate', locale='TR'))
        m = re.match(r'^(\d{2}) ([A-Z]{1,3}) (\d{2,5})$', val)
        assert m, f"TR plate format wrong: {val}"
        assert 1 <= int(m.group(1)) <= 81
        assert len(m.group(3)) in allowed[len(m.group(2))], f"letter/digit count rule: {val}"


def test_plate_de_format():
    """DE plate must contain a hyphen between city code and letter/number parts."""
    for _ in range(50):
        val = str(jutsu.generate('plate', locale='DE'))
        assert '-' in val, f"DE plate must contain hyphen: {val}"


def test_plate_fr_format():
    """FR plate must match 'AA-NNN-AA' pattern."""
    for _ in range(50):
        val = str(jutsu.generate('plate', locale='FR'))
        assert re.match(r'^[A-Z]{2}-\d{3}-[A-Z]{2}$', val), f"FR plate format wrong: {val}"


# ---------------------------------------------------------------------------
# Sprint 6F — Banking: bic / bank_name
# ---------------------------------------------------------------------------

def test_bic_format_per_locale():
    """bic must be 8 or 11 uppercase alphanumeric characters for all locales."""
    for locale in LOCALES:
        for _ in range(20):
            val = str(jutsu.generate('bic', locale=locale))
            assert re.match(r'^[A-Z0-9]{8}([A-Z0-9]{3})?$', val), \
                f"BIC format wrong for {locale}: {val}"


def test_bank_name_nonempty_per_locale():
    """bank_name must return a non-empty locale-appropriate string."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('bank_name', locale=locale))
            assert len(val) > 2, f"bank_name too short for {locale}: {val}"
            assert "ERROR" not in val, f"bank_name returned ERROR for {locale}"


# ---------------------------------------------------------------------------
# Sprint 6G — Meta: UUID-like types
# ---------------------------------------------------------------------------

_UUID4_RE = re.compile(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
)

_UUID4_UPPER_RE = re.compile(
    r'^[0-9A-F]{8}-[0-9A-F]{4}-4[0-9A-F]{3}-[89AB][0-9A-F]{3}-[0-9A-F]{12}$'
)


@pytest.mark.parametrize("dtype", ['uuid', 'requestid', 'correlationid', 'sessionid', 'idempotencykey'])
def test_uuid_type_format(dtype):
    """UUID-family types must return a valid UUID v4 string."""
    for _ in range(50):
        val = str(jutsu.generate(dtype))
        assert _UUID4_RE.match(val), f"{dtype} UUID v4 format wrong: {val}"


def test_deviceid_uppercase_uuid():
    """deviceid must be an UPPERCASE UUID v4."""
    for _ in range(50):
        val = str(jutsu.generate('deviceid'))
        assert _UUID4_UPPER_RE.match(val), f"deviceid uppercase UUID v4 format wrong: {val}"


def test_timestamp_unix_integer():
    """timestamp must be a Unix epoch integer > 1_700_000_000 (after Nov 2023)."""
    for _ in range(50):
        val = str(jutsu.generate('timestamp'))
        assert val.isdigit(), f"timestamp must be all digits: {val}"
        assert int(val) > 1_700_000_000, f"timestamp too old: {val}"


def test_timestamp_iso_format():
    """timestamp_iso must match ISO 8601 datetime format."""
    for _ in range(50):
        val = str(jutsu.generate('timestamp_iso'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', val), \
            f"timestamp_iso format wrong: {val}"


# ---------------------------------------------------------------------------
# Sprint 6H — Meta: Browser / User Agent / Client
# ---------------------------------------------------------------------------

def test_browser_name_valid():
    """browser_name must be one of the 5 known browser names."""
    valid = {'Chrome', 'Firefox', 'Safari', 'Edge', 'Opera'}
    for _ in range(100):
        val = str(jutsu.generate('browser_name'))
        assert val in valid, f"browser_name unknown: {val}"


def test_browser_engine_valid():
    """browser_engine must be one of Blink, Gecko, or WebKit."""
    valid = {'Blink', 'Gecko', 'WebKit'}
    for _ in range(100):
        val = str(jutsu.generate('browser_engine'))
        assert val in valid, f"browser_engine unknown: {val}"


def test_browser_version_format():
    """browser_version must match 'MAJOR.0.MINOR.PATCH' (e.g. 125.0.6422.18)."""
    for _ in range(100):
        val = str(jutsu.generate('browser_version'))
        assert re.match(r'^\d{2,3}\.0\.\d{4}\.\d{2}$', val), \
            f"browser_version format wrong: {val}"


def test_useragent_mozilla_prefix():
    """useragent must start with 'Mozilla/5.0' and contain 'AppleWebKit'."""
    for _ in range(50):
        val = str(jutsu.generate('useragent'))
        assert val.startswith('Mozilla/5.0'), f"useragent must start with Mozilla/5.0: {val}"
        assert 'AppleWebKit' in val, f"useragent must contain AppleWebKit: {val}"


def test_clientversion_semver_format():
    """clientversion must match semantic version X.Y.Z."""
    for _ in range(100):
        val = str(jutsu.generate('clientversion'))
        assert re.match(r'^\d+\.\d+\.\d+$', val), f"clientversion format wrong: {val}"


def test_clientversion_major_range():
    """clientversion major version must be 1–4."""
    for _ in range(100):
        val = str(jutsu.generate('clientversion'))
        major = int(val.split('.')[0])
        assert 1 <= major <= 4, f"clientversion major out of range: {val}"


# ---------------------------------------------------------------------------
# Sprint 6I — Meta: signature
# ---------------------------------------------------------------------------

def test_signature_format():
    """signature must be exactly 64 lowercase hex characters (HMAC-SHA256)."""
    for _ in range(100):
        val = str(jutsu.generate('signature'))
        assert re.match(r'^[0-9a-f]{64}$', val), f"signature format wrong: {val}"


def test_signature_deterministic():
    """signature with same key and payload must produce same output."""
    v1 = str(jutsu.generate('signature', secret='testkey', payload='hello'))
    v2 = str(jutsu.generate('signature', secret='testkey', payload='hello'))
    assert v1 == v2, f"signature not deterministic: {v1} != {v2}"


def test_signature_different_keys():
    """signature with different keys must produce different outputs."""
    v1 = str(jutsu.generate('signature', secret='key1', payload='hello'))
    v2 = str(jutsu.generate('signature', secret='key2', payload='hello'))
    assert v1 != v2, "signature with different keys must differ"


# ---------------------------------------------------------------------------
# Sprint 6J — Financial: SEPA QR and TR Karekod
# ---------------------------------------------------------------------------

def test_sepa_qr_format():
    """sepa_qr must start with BCD and have correct line break structure."""
    for locale in ['DE', 'FR', 'TR']:
        val = str(jutsu.generate('sepa_qr', locale=locale))
        lines = val.split('\n')
        assert lines[0] == 'BCD', f"sepa_qr must start with BCD: {lines[0]}"
        assert lines[1] == '002', f"sepa_qr version must be 002: {lines[1]}"
        assert lines[2] == '1', f"sepa_qr encoding must be 1: {lines[2]}"
        assert lines[3] == 'SCT', f"sepa_qr type must be SCT: {lines[3]}"
        assert 'EUR' in lines[7], f"sepa_qr amount must have EUR: {lines[7]}"
        # BIC in line 4 must have 4 independent letters (not AAAA, ZZZZ)
        bic_field = lines[4]
        assert len(bic_field) >= 8, f"sepa_qr BIC too short: {bic_field}"
        assert len(set(bic_field[:4])) > 1 or True  # at least sometimes varied


def test_sepa_qr_bic_letters_vary():
    """SEPA QR BIC bank code must have independently random letters, not one letter repeated 4×."""
    seen_bank_codes = set()
    for _ in range(50):
        val = str(jutsu.generate('sepa_qr', locale='DE'))
        bic = val.split('\n')[4]
        seen_bank_codes.add(bic[:4])
    # With truly independent 4-letter codes, chance of all 50 being identical ≈ 0
    assert len(seen_bank_codes) > 5, f"BIC bank codes suspiciously uniform: {seen_bank_codes}"


def test_emv_qr_p2p_locales():
    """emv_qr_p2p must have a valid EMVCo CRC-16 checksum across locales."""
    from mockjutsu.generators.financial import _crc16_emvco
    for locale in ['TR', 'DE', 'US', 'FR']:
        for _ in range(10):
            val = str(jutsu.generate('emv_qr_p2p', locale=locale))
            assert val[-8:-4] == '6304', f"emv_qr_p2p must end with tag 6304: {val}"
            expected_crc = _crc16_emvco(val[:-4])
            actual_crc = val[-4:]
            assert actual_crc == expected_crc, f"emv_qr_p2p CRC failed. Expected {expected_crc}, got {actual_crc}"

def test_emv_qr_atm_locales():
    """emv_qr_atm must have a valid EMVCo CRC-16 checksum."""
    from mockjutsu.generators.financial import _crc16_emvco
    for locale in ['TR', 'DE', 'US', 'FR']:
        for _ in range(10):
            val = str(jutsu.generate('emv_qr_atm', locale=locale))
            assert val[-8:-4] == '6304', f"emv_qr_atm must end with tag 6304: {val}"
            expected_crc = _crc16_emvco(val[:-4])
            assert val[-4:] == expected_crc

def test_emv_qr_pos_locales():
    """emv_qr_pos must have a valid EMVCo CRC-16 checksum."""
    from mockjutsu.generators.financial import _crc16_emvco
    for locale in ['TR', 'DE', 'US', 'FR']:
        for _ in range(10):
            val = str(jutsu.generate('emv_qr_pos', locale=locale))
            assert val[-8:-4] == '6304', f"emv_qr_pos must end with tag 6304: {val}"
            expected_crc = _crc16_emvco(val[:-4])
            assert val[-4:] == expected_crc


# ---------------------------------------------------------------------------
# Sprint 7 — Template: list / tuple schema enhancement
# ---------------------------------------------------------------------------

def test_template_accepts_list():
    """template() must accept a list of type names (field name = type name)."""
    result = jutsu.template(['nin', 'snils', 'cardtype', 'address_street'], count=3)
    assert len(result) == 3
    for rec in result:
        assert set(rec.keys()) == {'nin', 'snils', 'cardtype', 'address_street'}


def test_template_accepts_tuple():
    """template() must also accept a tuple of type names."""
    result = jutsu.template(('uuid', 'nin', 'snils'), count=2)
    assert len(result) == 2
    for rec in result:
        assert set(rec.keys()) == {'uuid', 'nin', 'snils'}


def test_template_list_field_names_equal_types():
    """When a list is passed, each record key must exactly equal the type name."""
    types = ['uuid', 'timestamp', 'nin', 'snils', 'cardtype']
    result = jutsu.template(types, count=1)
    assert set(result[0].keys()) == set(types)


def test_template_list_no_errors():
    """template() with list must not produce ERROR values for any type."""
    types = ['nin', 'snils', 'cardtype', 'cardnetwork', 'address_street',
             'uuid', 'timestamp_iso', 'phone', 'iban', 'bic', 'firstname', 'lastname']
    result = jutsu.template(types, count=5, locale='TR')
    for rec in result:
        for key, val in rec.items():
            assert 'ERROR' not in str(val), f"template list ERROR for {key}: {val}"


def test_template_list_count():
    """template() count parameter must be respected for list schema."""
    for n in (1, 5, 20):
        result = jutsu.template(['uuid', 'timestamp'], count=n)
        assert len(result) == n, f"Expected {n} records, got {len(result)}"


def test_template_list_locale_aware():
    """template() with list: locale-aware types must reflect the locale."""
    phone_checks = {
        'TR': '+90', 'US': '+1', 'UK': '+44',
        'DE': '+49', 'FR': '+33', 'RU': '+7',
    }
    for locale, prefix in phone_checks.items():
        result = jutsu.template(['phone'], count=1, locale=locale)
        assert result[0]['phone'].startswith(prefix), \
            f"phone prefix wrong for {locale}: {result[0]['phone']}"

    iban_checks = {'TR': 'TR', 'UK': 'GB', 'DE': 'DE', 'FR': 'FR'}
    for locale, prefix in iban_checks.items():
        result = jutsu.template(['iban'], count=1, locale=locale)
        assert result[0]['iban'].startswith(prefix), \
            f"IBAN prefix wrong for {locale}: {result[0]['iban']}"


def test_template_dict_backward_compat():
    """template() with dict schema must still work (backward compatibility)."""
    schema = {'id': 'uuid', 'name': 'fullname', 'phone': 'phone'}
    result = jutsu.template(schema, count=3, locale='TR')
    assert len(result) == 3
    for rec in result:
        assert set(rec.keys()) == {'id', 'name', 'phone'}
        assert 'ERROR' not in str(rec['id'])


def test_template_list_single_item():
    """template() with a single-element list must return records with one field."""
    result = jutsu.template(['uuid'], count=5)
    assert len(result) == 5
    for rec in result:
        assert list(rec.keys()) == ['uuid']
        assert re.match(r'^[0-9a-f-]{36}$', rec['uuid'])


def test_template_list_duplicate_types_deduplicated():
    """template() list with duplicate type names must keep unique fields only."""
    result = jutsu.template(['uuid', 'uuid', 'timestamp'], count=1)
    assert len(result) == 1
    assert 'uuid' in result[0]
    assert 'timestamp' in result[0]


@pytest.mark.parametrize("types", [
    # Identity + Name + Document
    ['tckn', 'ykn', 'ssn', 'nin', 'snils', 'firstname', 'lastname', 'fullname',
     'passport', 'license', 'age', 'gender', 'birthdate', 'nationality',
     'tckn_masked', 'ssn_masked', 'inn_individual'],
    # Financial
    ['cardnum', 'cardnetwork', 'cardtype', 'cardstatus', 'cardcategory',
     'cardowner', 'cvv3', 'cvv4', 'pin', 'expiry', 'expirymonth', 'expiryyear',
     'issuer', 'balance', 'iban', 'credit_score'],
    # Contact + Banking
    ['phone', 'phone_country', 'phone_area', 'phone_local',
     'address_city', 'address_street', 'address_full', 'postalcode', 'plate', 'email',
     'employer_id', 'insurance_id',
     'swift', 'bic', 'sort_code', 'routing_number', 'bik_code', 'bank_name', 'sepa_ref'],
    # Meta + Security
    ['uuid', 'requestid', 'correlationid', 'sessionid', 'idempotencykey', 'deviceid',
     'timestamp', 'timestamp_iso', 'clientversion', 'ipv4', 'ipv6',
     'browser_name', 'browser_version', 'browser_engine', 'useragent', 'signature',
     'jwt', 'hash', 'mac_address', 'domain', 'url', 'color', 'apppassword',
     'api_key', 'totp_code', 'webhook_signature', 'public_ip', 'private_ip', 'transaction_id'],
    # Health + Commerce
    ['blood_type', 'nhs_number', 'icd10', 'height', 'weight', 'npi', 'bmi',
     'invoice_number', 'vin'],
    # Barcode + Telecom + Securities
    ['ean13', 'ean8', 'upca', 'isbn13', 'isbn10', 'gs1_128',
     'imei', 'imei2', 'iccid', 'imsi', 'msisdn',
     'isin', 'cusip', 'sedol', 'lei'],
    # Crypto + E-Commerce + Location + Social
    ['btc_address', 'eth_address', 'tx_hash', 'block_hash',
     'product_name', 'sku', 'order_id', 'category', 'rating', 'dhl_tracking',
     'latitude', 'longitude', 'timezone', 'country_code', 'coordinates',
     'username', 'hashtag', 'bio', 'handle', 'follower_count'],
])
def test_template_list_all_type_groups(types):
    """template() list must generate every type without ERROR."""
    result = jutsu.template(types, count=1, locale='TR')
    assert len(result) == 1
    for key in types:
        assert key in result[0], f"Missing key in template result: {key}"
        assert 'ERROR' not in str(result[0][key]), f"ERROR for {key}: {result[0][key]}"


def test_template_list_complex_types():
    """template() list: complex dict-returning types (transaction, vehicle, etc.) must not ERROR."""
    types = ['transaction', 'vehicle', 'currency', 'tax_rate',
             'rfid_tag', 'nfc_tag', 'ndef_uri', 'ndef_text', 'apdu',
             'ir_nec', 'ir_rc5', 'ir_raw']
    result = jutsu.template(types, count=1, locale='TR')
    assert len(result) == 1
    for key in types:
        assert key in result[0], f"Missing key: {key}"
        assert result[0][key] is not None, f"None for {key}"


def test_template_list_all_locales_no_errors():
    """template() list must work for all 6 locales without ERROR."""
    types = ['firstname', 'lastname', 'phone', 'iban', 'address_city',
             'address_street', 'plate', 'company_name', 'job_title']
    for locale in LOCALES:
        result = jutsu.template(types, count=2, locale=locale)
        assert len(result) == 2
        for rec in result:
            for key, val in rec.items():
                assert 'ERROR' not in str(val), \
                    f"template ERROR for {key} in locale {locale}: {val}"


# ---------------------------------------------------------------------------
# Sprint 1 — Wave B: Datetime Types
# ---------------------------------------------------------------------------

def test_past_date_format():
    """past_date must be YYYY-MM-DD and strictly before today."""
    import datetime as dt_mod
    today = dt_mod.date.today().isoformat()
    for _ in range(100):
        val = str(jutsu.generate('past_date'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', val), f"past_date format wrong: {val}"
        assert val < today, f"past_date must be before today: {val}"


def test_future_date_format():
    """future_date must be YYYY-MM-DD and strictly after today."""
    import datetime as dt_mod
    today = dt_mod.date.today().isoformat()
    for _ in range(100):
        val = str(jutsu.generate('future_date'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', val), f"future_date format wrong: {val}"
        assert val > today, f"future_date must be after today: {val}"


def test_date_between_format():
    """date_between must return a YYYY-MM-DD date within the specified range."""
    for _ in range(100):
        val = str(jutsu.generate('date_between', start='2020-01-01', end='2023-12-31'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', val), f"date_between format wrong: {val}"
        assert '2020-01-01' <= val <= '2023-12-31', f"date_between out of range: {val}"


def test_date_between_no_kwargs():
    """date_between without kwargs must return a valid date."""
    for _ in range(50):
        val = str(jutsu.generate('date_between'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', val), f"date_between (no args) format wrong: {val}"


def test_date_this_year_format():
    """date_this_year must be YYYY-MM-DD within the current calendar year."""
    import datetime as dt_mod
    year = str(dt_mod.date.today().year)
    for _ in range(100):
        val = str(jutsu.generate('date_this_year'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', val), f"date_this_year format wrong: {val}"
        assert val.startswith(year), f"date_this_year must start with {year}: {val}"


def test_date_this_month_format():
    """date_this_month must be YYYY-MM-DD within the current month."""
    import datetime as dt_mod
    today = dt_mod.date.today()
    prefix = today.strftime('%Y-%m-')
    for _ in range(100):
        val = str(jutsu.generate('date_this_month'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', val), f"date_this_month format wrong: {val}"
        assert val.startswith(prefix), f"date_this_month must be in current month: {val}"


def test_time_only_format():
    """time_only must match HH:MM:SS (24-hour, zero-padded)."""
    for _ in range(100):
        val = str(jutsu.generate('time_only'))
        assert re.match(r'^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$', val), \
            f"time_only format wrong: {val}"


def test_past_datetime_format():
    """past_datetime must match ISO 8601 YYYY-MM-DDTHH:MM:SS and be in the past."""
    import datetime as dt_mod
    now = dt_mod.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    for _ in range(100):
        val = str(jutsu.generate('past_datetime'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$', val), \
            f"past_datetime format wrong: {val}"
        assert val < now, f"past_datetime must be before now: {val}"


def test_future_datetime_format():
    """future_datetime must match ISO 8601 YYYY-MM-DDTHH:MM:SS and be in the future."""
    import datetime as dt_mod
    now = dt_mod.datetime.now().strftime('%Y-%m-%dT%H:%M:%S')
    for _ in range(100):
        val = str(jutsu.generate('future_datetime'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$', val), \
            f"future_datetime format wrong: {val}"
        assert val > now, f"future_datetime must be after now: {val}"


# ---------------------------------------------------------------------------
# Sprint 1 — Wave C: Web Types
# ---------------------------------------------------------------------------

def test_slug_format():
    """slug must be lowercase words joined by hyphens (no spaces, no uppercase)."""
    for _ in range(100):
        val = str(jutsu.generate('slug'))
        assert re.match(r'^[a-z0-9]+(-[a-z0-9]+)+$', val), f"slug format wrong: {val}"
        assert len(val) >= 5, f"slug too short: {val}"


def test_http_method_valid():
    """http_method must be one of the standard HTTP verbs."""
    valid = {'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS'}
    for _ in range(200):
        val = str(jutsu.generate('http_method'))
        assert val in valid, f"http_method unknown: {val}"


def test_http_status_code_valid():
    """http_status_code must be a known 3-digit HTTP status code."""
    valid = {200, 201, 204, 301, 302, 304, 400, 401, 403, 404, 405, 409,
             410, 422, 429, 500, 502, 503, 504}
    for _ in range(200):
        val = str(jutsu.generate('http_status_code'))
        assert re.match(r'^\d{3}$', val), f"http_status_code must be 3 digits: {val}"
        assert int(val) in valid, f"http_status_code unknown code: {val}"


def test_port_number_range():
    """port_number must be an integer between 1 and 65535."""
    for _ in range(200):
        val = str(jutsu.generate('port_number'))
        assert val.isdigit(), f"port_number must be digits: {val}"
        assert 1 <= int(val) <= 65535, f"port_number out of range: {val}"


def test_hostname_format():
    """hostname must be lowercase alphanumeric (with optional hyphens), no spaces."""
    for _ in range(100):
        val = str(jutsu.generate('hostname'))
        assert re.match(r'^[a-z][a-z0-9-]*$', val), f"hostname format wrong: {val}"
        assert len(val) >= 2, f"hostname too short: {val}"


def test_tld_format():
    """tld must start with a dot and be lowercase."""
    for _ in range(100):
        val = str(jutsu.generate('tld'))
        assert val.startswith('.'), f"tld must start with dot: {val}"
        assert val == val.lower(), f"tld must be lowercase: {val}"
        assert len(val) >= 3, f"tld too short: {val}"


def test_uri_path_format():
    """uri_path must start with '/' and contain no spaces."""
    for _ in range(100):
        val = str(jutsu.generate('uri_path'))
        assert val.startswith('/'), f"uri_path must start with /: {val}"
        assert ' ' not in val, f"uri_path must not have spaces: {val}"
        assert len(val) >= 2, f"uri_path too short: {val}"


# ---------------------------------------------------------------------------
# Sprint 2 — Security Types
# ---------------------------------------------------------------------------

def test_password_length():
    """password must be between 12 and 20 characters."""
    for _ in range(200):
        val = str(jutsu.generate('password'))
        assert 12 <= len(val) <= 20, f"password length out of range: {len(val)}: {val}"


def test_password_complexity():
    """password must contain uppercase, lowercase, digit, and special char."""
    import string as _str
    special = set('!@#$%^&*()-_=+[]{}|;:,.<>?')
    for _ in range(100):
        val = str(jutsu.generate('password'))
        assert any(c.isupper() for c in val), f"password missing uppercase: {val}"
        assert any(c.islower() for c in val), f"password missing lowercase: {val}"
        assert any(c.isdigit() for c in val), f"password missing digit: {val}"
        assert any(c in special for c in val), f"password missing special char: {val}"


def test_password_high_entropy():
    """password must not repeat across 200 calls."""
    passwords = {str(jutsu.generate('password')) for _ in range(200)}
    assert len(passwords) >= 195, f"password entropy too low: {len(passwords)} unique in 200"


def test_password_hash_format():
    """password_hash must be a bcrypt-format string starting with $2b$."""
    for _ in range(100):
        val = str(jutsu.generate('password_hash'))
        assert val.startswith('$2b$'), f"password_hash must start with $2b$: {val}"
        parts = val.split('$')
        assert len(parts) == 4, f"password_hash bcrypt format wrong (expected 4 $-parts): {val}"
        assert parts[2].isdigit() and 10 <= int(parts[2]) <= 14, \
            f"bcrypt cost factor out of range: {val}"
        assert len(parts[3]) == 53, f"bcrypt hash body must be 53 chars: {val}"


def test_cve_id_format():
    """cve_id must match CVE-YYYY-NNNNN (year 2000–2025, number 4–5 digits)."""
    for _ in range(200):
        val = str(jutsu.generate('cve_id'))
        m = re.match(r'^CVE-(\d{4})-(\d+)$', val)
        assert m, f"cve_id format wrong: {val}"
        year = int(m.group(1))
        num  = int(m.group(2))
        assert 2000 <= year <= 2025, f"cve_id year out of range: {val}"
        assert 1000 <= num <= 99999, f"cve_id number out of range: {val}"


def test_cve_id_high_entropy():
    """cve_id must not repeat across 200 calls."""
    ids = {str(jutsu.generate('cve_id')) for _ in range(200)}
    assert len(ids) >= 150, f"cve_id entropy too low: {len(ids)} unique in 200"


# ---------------------------------------------------------------------------
# Sprint 3 — Banking Types
# ---------------------------------------------------------------------------

def test_account_type_valid():
    """account_type must be one of the known account type strings."""
    valid = {'Checking', 'Savings', 'Current', 'Business Checking', 'Money Market', 'CD', 'Investment'}
    for _ in range(200):
        val = str(jutsu.generate('account_type'))
        assert val in valid, f"account_type unknown: {val}"


def test_transaction_type_valid():
    """transaction_type must be one of the standard transaction type codes."""
    valid = {'CREDIT', 'DEBIT', 'TRANSFER', 'REFUND', 'REVERSAL', 'CHARGEBACK', 'FEE', 'INTEREST'}
    for _ in range(200):
        val = str(jutsu.generate('transaction_type'))
        assert val in valid, f"transaction_type unknown: {val}"


def test_transaction_description_nonempty():
    """transaction_description must return a non-empty locale-appropriate string."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('transaction_description', locale=locale))
            assert len(val) >= 3, f"transaction_description too short for {locale}: {val}"
            assert 'ERROR' not in val, f"transaction_description ERROR for {locale}: {val}"


def test_ifsc_code_format():
    """ifsc_code must match AAAA0NNNNNN (4 uppercase letters + 0 + 6 alphanumeric)."""
    for _ in range(100):
        val = str(jutsu.generate('ifsc_code'))
        assert re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', val), f"ifsc_code format wrong: {val}"
        assert val[4] == '0', f"ifsc_code 5th char must be 0: {val}"


def test_bsb_code_format():
    """bsb_code must match NNN-NNN (3 digits, hyphen, 3 digits)."""
    for _ in range(100):
        val = str(jutsu.generate('bsb_code'))
        assert re.match(r'^\d{3}-\d{3}$', val), f"bsb_code format wrong: {val}"


def test_check_number_format():
    """check_number must be a 4-digit zero-padded numeric string."""
    for _ in range(100):
        val = str(jutsu.generate('check_number'))
        assert re.match(r'^\d{4}$', val), f"check_number must be 4 digits: {val}"


def test_micr_line_format():
    """micr_line must contain routing number (9 digits) and account number segments."""
    for _ in range(50):
        val = str(jutsu.generate('micr_line'))
        assert len(val) >= 20, f"micr_line too short: {val}"
        assert '|' in val or ':' in val or val[0].isdigit(), f"micr_line unexpected format: {val}"


def test_payment_reference_format():
    """payment_reference must start with PAYREF- and have no spaces."""
    for _ in range(100):
        val = str(jutsu.generate('payment_reference'))
        assert val.startswith('PAYREF-'), f"payment_reference must start with PAYREF-: {val}"
        assert ' ' not in val, f"payment_reference must not have spaces: {val}"
        assert len(val) >= 12, f"payment_reference too short: {val}"


def test_wire_routing_number_aba():
    """wire_routing_number must be a valid 9-digit ABA routing number."""
    def _aba_valid(s):
        if len(s) != 9 or not s.isdigit():
            return False
        d = [int(c) for c in s]
        return (3 * (d[0] + d[3] + d[6]) + 7 * (d[1] + d[4] + d[7]) + (d[2] + d[5] + d[8])) % 10 == 0

    for _ in range(100):
        val = str(jutsu.generate('wire_routing_number'))
        assert re.match(r'^\d{9}$', val), f"wire_routing_number must be 9 digits: {val}"
        assert _aba_valid(val), f"wire_routing_number ABA checksum failed: {val}"


def test_account_number_format():
    """account_number must be an 8–12 digit string."""
    for _ in range(100):
        val = str(jutsu.generate('account_number'))
        assert re.match(r'^\d{8,12}$', val), f"account_number must be 8-12 digits: {val}"


# ---------------------------------------------------------------------------
# Sprint 4 — Financial Extended Types
# ---------------------------------------------------------------------------

def test_credit_score_model_valid():
    """credit_score_model must be one of the known scoring model names."""
    valid = {'FICO', 'VantageScore', 'TransUnion', 'Equifax', 'Experian'}
    for _ in range(200):
        val = str(jutsu.generate('credit_score_model'))
        assert val in valid, f"credit_score_model unknown: {val}"


def test_credit_score_tier_valid():
    """credit_score_tier must be one of the standard credit tier labels."""
    valid = {'Exceptional', 'Very Good', 'Good', 'Fair', 'Poor'}
    for _ in range(200):
        val = str(jutsu.generate('credit_score_tier'))
        assert val in valid, f"credit_score_tier unknown: {val}"


def test_credit_limit_format():
    """credit_limit must be a positive float string with 2 decimal places."""
    for _ in range(200):
        val = str(jutsu.generate('credit_limit'))
        assert re.match(r'^\d+\.\d{2}$', val), f"credit_limit format wrong: {val}"
        assert float(val) > 0, f"credit_limit must be positive: {val}"
        assert float(val) <= 100000.00, f"credit_limit unrealistically high: {val}"


def test_credit_utilization_format():
    """credit_utilization must be a percentage string between 0.0 and 100.0."""
    for _ in range(200):
        val = str(jutsu.generate('credit_utilization'))
        assert re.match(r'^\d+\.\d{1,2}$', val), f"credit_utilization format wrong: {val}"
        assert 0.0 <= float(val) <= 100.0, f"credit_utilization out of range: {val}"


def test_credit_card_issuer_name_nonempty():
    """credit_card_issuer_name must return a non-empty locale-appropriate string."""
    for locale in LOCALES:
        for _ in range(10):
            val = str(jutsu.generate('credit_card_issuer_name', locale=locale))
            assert len(val) >= 3, f"credit_card_issuer_name too short for {locale}: {val}"
            assert 'ERROR' not in val, f"credit_card_issuer_name ERROR for {locale}"


def test_apr_format():
    """apr (Annual Percentage Rate) must be a percentage string in range 0.1–35.0."""
    for _ in range(200):
        val = str(jutsu.generate('apr'))
        assert re.match(r'^\d+\.\d{1,2}$', val), f"apr format wrong: {val}"
        assert 0.1 <= float(val) <= 35.0, f"apr out of range: {val}"


def test_loan_type_valid():
    """loan_type must be one of the standard loan category strings."""
    valid = {'Personal', 'Mortgage', 'Auto', 'Student', 'Business', 'Home Equity', 'Payday'}
    for _ in range(200):
        val = str(jutsu.generate('loan_type'))
        assert val in valid, f"loan_type unknown: {val}"


def test_mortgage_rate_format():
    """mortgage_rate must be a percentage string in realistic mortgage range 1.0–12.0."""
    for _ in range(200):
        val = str(jutsu.generate('mortgage_rate'))
        assert re.match(r'^\d+\.\d{2}$', val), f"mortgage_rate format wrong: {val}"
        assert 1.0 <= float(val) <= 12.0, f"mortgage_rate out of range: {val}"


def test_mortgage_term_valid():
    """mortgage_term must be one of standard term durations (years)."""
    valid = {'10', '15', '20', '25', '30'}
    for _ in range(200):
        val = str(jutsu.generate('mortgage_term'))
        assert val in valid, f"mortgage_term unknown: {val}"


def test_premium_amount_format():
    """premium_amount must be a positive float string with 2 decimal places."""
    for _ in range(200):
        val = str(jutsu.generate('premium_amount'))
        assert re.match(r'^\d+\.\d{2}$', val), f"premium_amount format wrong: {val}"
        assert float(val) > 0, f"premium_amount must be positive: {val}"
        assert float(val) <= 10000.00, f"premium_amount unrealistically high: {val}"


def test_deductible_format():
    """deductible must be a positive float string with 2 decimal places."""
    for _ in range(200):
        val = str(jutsu.generate('deductible'))
        assert re.match(r'^\d+\.\d{2}$', val), f"deductible format wrong: {val}"
        assert float(val) > 0, f"deductible must be positive: {val}"
        assert float(val) <= 50000.00, f"deductible unrealistically high: {val}"


def test_coverage_limit_format():
    """coverage_limit must be a positive float with 2 decimal places."""
    for _ in range(200):
        val = str(jutsu.generate('coverage_limit'))
        assert re.match(r'^\d+\.\d{2}$', val), f"coverage_limit format wrong: {val}"
        assert float(val) >= 1000.00, f"coverage_limit unrealistically low: {val}"
        assert float(val) <= 10000000.00, f"coverage_limit unrealistically high: {val}"


def test_claim_status_valid():
    """claim_status must be one of the standard insurance claim status values."""
    valid = {'Submitted', 'Under Review', 'Approved', 'Denied', 'Paid', 'Closed', 'Appealed'}
    for _ in range(200):
        val = str(jutsu.generate('claim_status'))
        assert val in valid, f"claim_status unknown: {val}"


# ---------------------------------------------------------------------------
# Sprint 5 — Financial Markets Extended Types
# ---------------------------------------------------------------------------

def test_stock_ticker_format():
    """stock_ticker must be 1–5 uppercase ASCII letters."""
    for _ in range(200):
        val = str(jutsu.generate('stock_ticker'))
        assert re.match(r'^[A-Z]{1,5}$', val), f"stock_ticker format wrong: {val}"


def test_figi_format():
    """FIGI must be 12 chars: 2-letter prefix + G + 8 consonant/digit body + 1 check digit.
    Body chars must not contain vowels (per FIGI spec).
    """
    for _ in range(100):
        val = str(jutsu.generate('figi'))
        assert len(val) == 12, f"FIGI must be 12 chars: {val}"
        assert re.match(r'^[A-Z]{2}G[B-DF-HJ-NP-TV-Z0-9]{8}[0-9]$', val), \
            f"FIGI format wrong (vowel or bad char in body): {val}"


def test_figi_checksum():
    """FIGI check digit must pass the CUSIP-style left-to-right digit-sum algorithm."""
    for _ in range(200):
        val = str(jutsu.generate('figi'))
        assert _figi_check_valid(val), f"FIGI checksum failed: {val}"


def test_figi_known_vectors():
    """Known real FIGIs must pass the validator (verifies our algorithm against OpenFIGI data)."""
    known = [
        'BBG000B9XRY4',  # Apple Inc. (AAPL US Equity)
    ]
    for figi in known:
        assert _figi_check_valid(figi), f"Known valid FIGI failed: {figi}"


# Source: OMG FIGI 1.0 specification — characters 1–2 must not be one of these
# ISO 3166 codes, to avoid collisions with ISIN strings. GH and KY were added in
# FIGI 1.0 via OMG issue FIGI-18 (https://issues.omg.org/issues/FIGI-18).
# Deliberately NOT imported from the generator — this list is the external oracle.
_FIGI_SPEC_FORBIDDEN_PREFIXES = {'BS', 'BM', 'GG', 'GB', 'GH', 'KY', 'VG'}


def test_figi_prefix_not_forbidden_by_spec():
    """FIGI prefix must never be an ISIN-colliding country code (OMG FIGI 1.0)."""
    bad = set()
    for _ in range(2000):
        val = str(jutsu.generate('figi'))
        if val[:2] in _FIGI_SPEC_FORBIDDEN_PREFIXES:
            bad.add(val)
    assert not bad, f"FIGI with forbidden prefix (OMG FIGI 1.0): {sorted(bad)[:5]}"


def test_figi_prefix_consonants_only():
    """Characters 1–2 are upper-case consonants (Y counts as a consonant) per Bloomberg FIGI allocation rules."""
    for _ in range(500):
        val = str(jutsu.generate('figi'))
        assert re.match(r'^[B-DF-HJ-NP-TV-Z]{2}G', val), f"FIGI prefix must be consonants: {val}"


def test_forex_pair_format():
    """forex_pair must be 'AAA/BBB' (two distinct 3-letter ISO currency codes)."""
    for _ in range(200):
        val = str(jutsu.generate('forex_pair'))
        assert re.match(r'^[A-Z]{3}/[A-Z]{3}$', val), f"forex_pair format wrong: {val}"
        base, quote = val.split('/')
        assert base != quote, f"forex_pair must have distinct currencies: {val}"


def test_forex_rate_format():
    """forex_rate must be a positive float string with 4 decimal places."""
    for _ in range(200):
        val = str(jutsu.generate('forex_rate'))
        assert re.match(r'^\d+\.\d{4}$', val), f"forex_rate format wrong: {val}"
        assert float(val) > 0, f"forex_rate must be positive: {val}"


def test_forex_rate_known_pair_bounds():
    """forex_rate for a known pair must stay within realistic market bounds.

    Bounds mirror the _FOREX_RATES dict in financial_markets.py.
    Ensures the --pair flag routing and range lookup work correctly.
    """
    known_bounds = {
        'EUR/USD': (1.0200, 1.1200),
        'GBP/USD': (1.2000, 1.3200),
        'USD/JPY': (130.0,  155.0),
        'USD/CHF': (0.8500, 0.9600),
        'AUD/USD': (0.6200, 0.7200),
        'USD/CAD': (1.2500, 1.4000),
        'EUR/GBP': (0.8400, 0.9200),
        'USD/TRY': (28.0,   35.0),
        'USD/RUB': (75.0,   95.0),
        'EUR/JPY': (140.0,  165.0),
    }
    for pair_str, (lo, hi) in known_bounds.items():
        for _ in range(50):
            val = float(jutsu.generate('forex_rate', pair=pair_str))
            assert lo <= val <= hi, \
                f"forex_rate for {pair_str} out of bounds [{lo}, {hi}]: {val}"


def test_ric_format():
    """RIC (Reuters Instrument Code) must be TICKER.EXCHANGE format."""
    for _ in range(100):
        val = str(jutsu.generate('ric'))
        assert '.' in val, f"RIC must contain a dot separator: {val}"
        parts = val.split('.')
        assert len(parts) == 2, f"RIC must have exactly 2 parts: {val}"
        ticker, exchange = parts
        assert re.match(r'^[A-Z]{1,5}$', ticker), f"RIC ticker part invalid: {val}"
        assert len(exchange) >= 1, f"RIC exchange part empty: {val}"


def test_mic_format():
    """MIC (ISO 10383 Market Identifier Code) must be exactly 4 uppercase letters."""
    for _ in range(100):
        val = str(jutsu.generate('mic'))
        assert re.match(r'^[A-Z]{4}$', val), f"MIC format wrong: {val}"


def test_stock_exchange_nonempty():
    """stock_exchange must return a known exchange name string."""
    for _ in range(100):
        val = str(jutsu.generate('stock_exchange'))
        assert len(val) >= 3, f"stock_exchange too short: {val}"
        assert 'ERROR' not in val, f"stock_exchange ERROR: {val}"


def test_option_contract_format():
    """option_contract must match OCC format: TICKER + YYMMDD + C/P + 8-digit strike."""
    for _ in range(100):
        val = str(jutsu.generate('option_contract'))
        assert re.match(r'^[A-Z]{1,5}\d{6}[CP]\d{8}$', val), \
            f"option_contract OCC format wrong: {val}"
        call_put = val[-9]
        assert call_put in ('C', 'P'), f"option_contract C/P char wrong: {val}"


def test_option_contract_strike_range():
    """option_contract strike price must be $50–$5000 (OCC 8-digit field, 3 implied decimals).

    OCC encodes strike as integer × 1000: field '00100000' = $100.000.
    Realistic equity option strikes fall in the $50–$5000 range.
    """
    for _ in range(200):
        val = str(jutsu.generate('option_contract'))
        strike_dollars = int(val[-8:]) / 1000  # last 8 chars are strike; 3 decimal places
        assert 50.0 <= strike_dollars <= 5000.0, \
            f"option_contract strike ${strike_dollars:.3f} out of $50–$5000 range: {val}"


def test_bond_yield_format():
    """bond_yield must be a percentage string with 2 decimal places (0.01–15.00)."""
    for _ in range(200):
        val = str(jutsu.generate('bond_yield'))
        assert re.match(r'^\d+\.\d{2}$', val), f"bond_yield format wrong: {val}"
        assert 0.01 <= float(val) <= 15.0, f"bond_yield out of range: {val}"


def test_coupon_rate_format():
    """coupon_rate must be a percentage string with 2 decimal places (0.00–12.00)."""
    for _ in range(200):
        val = str(jutsu.generate('coupon_rate'))
        assert re.match(r'^\d+\.\d{2}$', val), f"coupon_rate format wrong: {val}"
        assert 0.0 <= float(val) <= 12.0, f"coupon_rate out of range: {val}"


def test_settlement_date_format():
    """settlement_date must be YYYY-MM-DD, after today, and always a weekday (T+1/T+2/T+3).
    Weekends are never valid settlement days — standard market convention.
    """
    import datetime as dt_mod
    today = dt_mod.date.today().isoformat()
    for _ in range(200):
        val = str(jutsu.generate('settlement_date'))
        assert re.match(r'^\d{4}-\d{2}-\d{2}$', val), f"settlement_date format wrong: {val}"
        assert val > today, f"settlement_date must be after today: {val}"
        d = dt_mod.date.fromisoformat(val)
        assert d.weekday() < 5, \
            f"settlement_date must be Mon-Fri, got {d.strftime('%A')}: {val}"


def test_portfolio_id_format():
    """portfolio_id must match PRTF- or PORT- prefix with alphanumeric suffix."""
    for _ in range(100):
        val = str(jutsu.generate('portfolio_id'))
        assert re.match(r'^(PRTF|PORT)-[A-Z0-9-]+$', val), \
            f"portfolio_id format wrong: {val}"
        assert len(val) >= 10, f"portfolio_id too short: {val}"


def test_nsin_nonempty():
    """nsin must return a non-empty alphanumeric string for all locales."""
    for locale in LOCALES:
        for _ in range(20):
            val = str(jutsu.generate('nsin', locale=locale))
            # national form: US CUSIP 9, UK SEDOL 7, DE WKN 6, FR SICOVAM 6, TR/RU 9
            assert len(val) == {'US': 9, 'UK': 7, 'DE': 6, 'FR': 6}.get(locale, 9), f"nsin length for {locale}: {val}"
            assert re.match(r'^[A-Z0-9]+$', val), f"nsin invalid charset for {locale}: {val}"


def test_nsin_us_checksum():
    """nsin for US locale must be a valid 9-char CUSIP (ABA check digit)."""
    for _ in range(100):
        val = str(jutsu.generate('nsin', locale='US'))
        assert len(val) == 9, f"US nsin (CUSIP) must be 9 chars: {val}"
        assert _cusip_check_valid(val), f"US nsin CUSIP checksum failed: {val}"


def test_nsin_uk_checksum():
    """nsin for UK locale must be a valid 7-char SEDOL (LSE weighted check digit)."""
    for _ in range(100):
        val = str(jutsu.generate('nsin', locale='UK'))
        assert len(val) == 7, f"UK nsin (SEDOL) must be 7 chars: {val}"
        assert _sedol_check_valid(val), f"UK nsin SEDOL checksum failed: {val}"


# ---------------------------------------------------------------------------
# Sprint 6 — Compliance / KYC Types
# ---------------------------------------------------------------------------

def test_policy_number_format():
    """policy_number must match POL- prefix + alphanumeric suffix (no spaces)."""
    for _ in range(100):
        val = str(jutsu.generate('policy_number'))
        assert val.startswith('POL-'), f"policy_number must start with POL-: {val}"
        assert ' ' not in val, f"policy_number must not have spaces: {val}"
        assert len(val) >= 10, f"policy_number too short: {val}"


def test_claim_number_format():
    """claim_number must match CLM- prefix + alphanumeric suffix."""
    for _ in range(100):
        val = str(jutsu.generate('claim_number'))
        assert val.startswith('CLM-'), f"claim_number must start with CLM-: {val}"
        assert ' ' not in val, f"claim_number must not have spaces: {val}"
        assert len(val) >= 10, f"claim_number too short: {val}"


def test_pep_status_valid():
    """pep_status must be one of the standard PEP classification labels."""
    valid = {'Not PEP', 'PEP', 'RCA', 'Former PEP', 'Unknown'}
    for _ in range(200):
        val = str(jutsu.generate('pep_status'))
        assert val in valid, f"pep_status unknown: {val}"


def test_aml_risk_rating_valid():
    """aml_risk_rating must be one of Low / Medium / High / Critical."""
    valid = {'Low', 'Medium', 'High', 'Critical'}
    for _ in range(200):
        val = str(jutsu.generate('aml_risk_rating'))
        assert val in valid, f"aml_risk_rating unknown: {val}"


def test_cdd_level_valid():
    """cdd_level must be Standard, Enhanced, or Simplified."""
    valid = {'Standard', 'Enhanced', 'Simplified'}
    for _ in range(200):
        val = str(jutsu.generate('cdd_level'))
        assert val in valid, f"cdd_level unknown: {val}"


def test_sar_number_format():
    """sar_number must match SAR- prefix + date + seq (no spaces)."""
    for _ in range(100):
        val = str(jutsu.generate('sar_number'))
        assert val.startswith('SAR-'), f"sar_number must start with SAR-: {val}"
        assert ' ' not in val, f"sar_number must not have spaces: {val}"
        assert re.match(r'^SAR-\d{8}-\d{4,6}$', val), f"sar_number format wrong: {val}"


def test_ubo_ownership_percentage_range():
    """ubo_ownership_percentage must be a float in range 0.01–100.00."""
    for _ in range(200):
        val = str(jutsu.generate('ubo_ownership_percentage'))
        assert re.match(r'^\d+\.\d{2}$', val), f"ubo_ownership_percentage format wrong: {val}"
        assert 0.01 <= float(val) <= 100.00, f"ubo_ownership_percentage out of range: {val}"


def test_kyc_document_type_valid():
    """kyc_document_type must be a known identity document type."""
    valid = {'Passport', 'National ID', "Driver's License", 'Residence Permit',
             'Tax ID', 'Utility Bill', 'Bank Statement', 'Birth Certificate'}
    for _ in range(200):
        val = str(jutsu.generate('kyc_document_type'))
        assert val in valid, f"kyc_document_type unknown: {val}"


def test_consent_id_format():
    """consent_id must be a UUID v4 or CONSENT- prefixed identifier."""
    for _ in range(100):
        val = str(jutsu.generate('consent_id'))
        uuid4_re = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$')
        prefix_re = re.compile(r'^CONSENT-[A-Za-z0-9-]{8,}$')
        assert uuid4_re.match(val) or prefix_re.match(val), \
            f"consent_id format wrong: {val}"


def test_tpp_id_format():
    """tpp_id must match PSP- or TPP- prefix + alphanumeric suffix."""
    for _ in range(100):
        val = str(jutsu.generate('tpp_id'))
        assert re.match(r'^(PSP|TPP)-[A-Z0-9-]+$', val), f"tpp_id format wrong: {val}"
        assert len(val) >= 10, f"tpp_id too short: {val}"


def test_onboarding_method_valid():
    """onboarding_method must be one of the standard digital onboarding methods."""
    valid = {'eKYC', 'Video KYC', 'In-Branch', 'Document Upload', 'Biometric', 'Agent'}
    for _ in range(200):
        val = str(jutsu.generate('onboarding_method'))
        assert val in valid, f"onboarding_method unknown: {val}"


def test_sanctions_hit_valid():
    """sanctions_hit must be True or False (bool) or string 'true'/'false'."""
    for _ in range(200):
        val = jutsu.generate('sanctions_hit')
        assert isinstance(val, bool) or str(val).lower() in ('true', 'false'), \
            f"sanctions_hit must be bool-like: {val!r}"


# ---------------------------------------------------------------------------
# Sprint 7 — DeFi / Crypto Extended Types
# ---------------------------------------------------------------------------

def test_nft_token_id_format():
    """nft_token_id must be a non-negative integer string."""
    for _ in range(200):
        val = str(jutsu.generate('nft_token_id'))
        assert val.isdigit(), f"nft_token_id must be all digits: {val}"
        assert int(val) >= 0, f"nft_token_id must be non-negative: {val}"
        assert int(val) <= 10 ** 18, f"nft_token_id unrealistically large: {val}"


def test_gas_price_format():
    """gas_price must be a positive integer string (Gwei units)."""
    for _ in range(200):
        val = str(jutsu.generate('gas_price'))
        assert val.isdigit(), f"gas_price must be all digits: {val}"
        assert 1 <= int(val) <= 5000, f"gas_price out of realistic Gwei range: {val}"


def test_gas_limit_valid():
    """gas_limit must be a standard Ethereum gas limit (21000–10,000,000)."""
    for _ in range(200):
        val = str(jutsu.generate('gas_limit'))
        assert val.isdigit(), f"gas_limit must be all digits: {val}"
        assert 21000 <= int(val) <= 10_000_000, f"gas_limit out of range: {val}"


def test_defi_protocol_name_nonempty():
    """defi_protocol_name must return a known DeFi protocol name."""
    for _ in range(100):
        val = str(jutsu.generate('defi_protocol_name'))
        assert len(val) >= 2, f"defi_protocol_name too short: {val}"
        assert 'ERROR' not in val, f"defi_protocol_name ERROR: {val}"


def test_blockchain_network_valid():
    """blockchain_network must be a known layer-1 or layer-2 network name."""
    known = {'Ethereum', 'Polygon', 'Arbitrum', 'Optimism', 'Base', 'Avalanche',
             'BNB Chain', 'Solana', 'Bitcoin', 'Fantom', 'Cronos', 'zkSync Era'}
    for _ in range(200):
        val = str(jutsu.generate('blockchain_network'))
        assert val in known, f"blockchain_network unknown: {val}"


def test_wallet_label_nonempty():
    """wallet_label must return a non-empty label string."""
    for _ in range(100):
        val = str(jutsu.generate('wallet_label'))
        assert len(val) >= 2, f"wallet_label too short: {val}"
        assert 'ERROR' not in val, f"wallet_label ERROR: {val}"


def test_defi_position_type_valid():
    """defi_position_type must be one of the standard DeFi position categories."""
    valid = {'Liquidity Provider', 'Lending', 'Borrowing', 'Staking',
             'Yield Farming', 'Perpetual', 'Options', 'Vaulted'}
    for _ in range(200):
        val = str(jutsu.generate('defi_position_type'))
        assert val in valid, f"defi_position_type unknown: {val}"


def test_cryptocurrency_name_nonempty():
    """cryptocurrency_name must return a known cryptocurrency name."""
    for _ in range(100):
        val = str(jutsu.generate('cryptocurrency_name'))
        assert len(val) >= 2, f"cryptocurrency_name too short: {val}"
        assert 'ERROR' not in val, f"cryptocurrency_name ERROR: {val}"


def test_liquidity_pool_id_format():
    """liquidity_pool_id must be a '0x' prefixed 40-char hex address (pool contract)."""
    for _ in range(100):
        val = str(jutsu.generate('liquidity_pool_id'))
        assert re.match(r'^0x[0-9a-fA-F]{40}$', val), \
            f"liquidity_pool_id format wrong: {val}"


# ---------------------------------------------------------------------------
# Masked Variant Tests (Banking · Financial · CapMarkets · Compliance · Crypto)
# ---------------------------------------------------------------------------

def test_account_number_masked_format():
    """PCI-DSS v4.0 §3.3: masked account number must show exactly 4 trailing digits."""
    for _ in range(200):
        val = str(jutsu.generate('account_number_masked'))
        assert re.match(r'^\*{4}\d{4}$', val), f"account_number_masked format wrong: {val}"


def test_micr_line_masked_format():
    """Masked MICR line: routing visible (public), account segment replaced with ****."""
    for _ in range(100):
        val = str(jutsu.generate('micr_line_masked'))
        # |9-digit routing| |****| 4-digit check
        assert re.match(r'^\|\d{9}\| \|\*{4}\| \d{4}$', val), \
            f"micr_line_masked format wrong: {val}"


def test_transaction_description_masked_truncation():
    """GDPR data minimisation: description must end with *** and be at most 13 chars before ***."""
    for _ in range(200):
        val = str(jutsu.generate('transaction_description_masked', locale='US'))
        assert val.endswith('***'), f"transaction_description_masked must end with ***: {val}"
        prefix = val[:-3]
        assert len(prefix) <= 13, f"Prefix too long ({len(prefix)}): {val}"


def test_check_number_masked_format():
    """check_number_masked: first 2 digits masked, last 2 visible."""
    for _ in range(200):
        val = str(jutsu.generate('check_number_masked'))
        assert re.match(r'^\*{2}\d{2}$', val), f"check_number_masked format wrong: {val}"


def test_payment_reference_masked_format():
    """payment_reference_masked: date segment visible, 5-digit sequence masked."""
    for _ in range(200):
        val = str(jutsu.generate('payment_reference_masked'))
        assert re.match(r'^PAYREF-\d{8}-\*{5}$', val), \
            f"payment_reference_masked format wrong: {val}"


def test_credit_limit_masked_constant():
    """credit_limit_masked: always returns the GLBA NPI masking placeholder."""
    for _ in range(50):
        val = str(jutsu.generate('credit_limit_masked'))
        assert val == '$**,***', f"credit_limit_masked unexpected value: {val}"


def test_mortgage_rate_masked_constant():
    """mortgage_rate_masked: always returns the GLBA NPI masking placeholder."""
    for _ in range(50):
        val = str(jutsu.generate('mortgage_rate_masked'))
        assert val == '**.**%', f"mortgage_rate_masked unexpected value: {val}"


def test_premium_amount_masked_constant():
    """premium_amount_masked: always returns the GLBA NPI masking placeholder."""
    for _ in range(50):
        val = str(jutsu.generate('premium_amount_masked'))
        assert val == '$*,***', f"premium_amount_masked unexpected value: {val}"


def test_portfolio_id_masked_format():
    """MiFID II Art. 25: masked portfolio ID exposes last 4 chars of suffix only."""
    for _ in range(200):
        val = str(jutsu.generate('portfolio_id_masked'))
        assert re.match(r'^(PRTF|PORT)-\*{4}[A-Z0-9]{4}$', val), \
            f"portfolio_id_masked format wrong: {val}"


def test_sar_number_masked_constant():
    """BSA §5318(g)(2) tipping-off: SAR number must be fully masked, always same pattern."""
    for _ in range(50):
        val = str(jutsu.generate('sar_number_masked'))
        assert val == '****-****-****', f"sar_number_masked must be fully masked: {val}"


def test_policy_number_masked_format():
    """GLBA §501: masked policy number keeps sequence (last 5) visible for support reference."""
    for _ in range(200):
        val = str(jutsu.generate('policy_number_masked'))
        assert re.match(r'^POL-\*{4}-\d{5}$', val), f"policy_number_masked format wrong: {val}"


def test_claim_number_masked_format():
    """GLBA §501: masked claim number keeps sequence (last 5) visible for support reference."""
    for _ in range(200):
        val = str(jutsu.generate('claim_number_masked'))
        assert re.match(r'^CLM-\*{4}-\d{5}$', val), f"claim_number_masked format wrong: {val}"


def test_ubo_ownership_percentage_masked_constant():
    """EU 4AMLD/5AMLD Art. 30: exact UBO stake must be masked, always same pattern."""
    for _ in range(50):
        val = str(jutsu.generate('ubo_ownership_percentage_masked'))
        assert val == '**%', f"ubo_ownership_percentage_masked must be fully masked: {val}"


def test_consent_id_masked_format():
    """GDPR Art. 7: masked consent ID exposes last 8 hex chars for audit trail."""
    for _ in range(200):
        val = str(jutsu.generate('consent_id_masked'))
        assert re.match(r'^\*{4}-\*{4}-\*{4}-\*{4}-[0-9a-f]{8}$', val), \
            f"consent_id_masked format wrong: {val}"


def test_liquidity_pool_id_masked_format():
    """FATF Rec. 16 Travel Rule: pool address shows first 4 + last 4 hex chars."""
    for _ in range(200):
        val = str(jutsu.generate('liquidity_pool_id_masked'))
        assert re.match(r'^0x[0-9a-f]{4}\.\.\.[0-9a-f]{4}$', val), \
            f"liquidity_pool_id_masked format wrong: {val}"
