"""
mock-jutsu — Advanced Financial Generator (Global Formats)
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)
"""

import math
import random
import secrets
from datetime import datetime
from decimal import Decimal
from mockjutsu.generators.name_data import NAME_POOLS
from mockjutsu.generators.banking import BankingGenerator
from mockjutsu.algorithms import luhn_check_digit, random_iban, to_ascii
from mockjutsu.errors import InvalidParameterError
from mockjutsu.params import resolve_range

def _crc16_emvco(data: str) -> str:
    crc = 0xFFFF
    for char in data:
        crc ^= ord(char) << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc = crc << 1
            crc &= 0xFFFF
    return f"{crc:04X}"

# IIN ranges per ISO/IEC 7812 registry (see https://en.wikipedia.org/wiki/Payment_card_number).
# Each range is (low, high, prefix_length); a range is picked uniformly, then a prefix inside it,
# so small ranges (e.g. Mastercard 51-55) are not drowned out by large ones (2221-2720).
CARD_NETWORKS = {
    "visa":       {"ranges": [(4, 4, 1)], "length": 16},
    "mastercard": {"ranges": [(51, 55, 2), (2221, 2720, 4)], "length": 16},
    "amex":       {"ranges": [(34, 34, 2), (37, 37, 2)], "length": 15},
    "diners":     {"ranges": [(30, 30, 2), (36, 36, 2), (38, 39, 2)], "length": 14},
    "discover":   {"ranges": [(6011, 6011, 4), (644, 649, 3), (65, 65, 2)], "length": 16},
    "jcb":        {"ranges": [(3528, 3589, 4)], "length": 16},
    "unionpay":   {"ranges": [(62, 62, 2)], "length": 16},
    "maestro":    {"ranges": [(5018, 5018, 4), (5020, 5020, 4), (5038, 5038, 4), (5893, 5893, 4),
                              (6304, 6304, 4), (6759, 6759, 4), (6761, 6763, 4)], "length": 16},
    "mir":        {"ranges": [(2200, 2204, 4)], "length": 16},
    "troy":       {"ranges": [(9792, 9792, 4)], "length": 16},
    "rupay":      {"ranges": [(60, 60, 2), (65, 65, 2), (81, 82, 2), (508, 508, 3)], "length": 16},
}

# Accepted spellings → canonical network key (compared after normalise_network()).
_CARD_NETWORK_ALIASES = {
    "mc": "mastercard", "mastercard": "mastercard",
    "amex": "amex", "americanexpress": "amex",
    "diners": "diners", "dinersclub": "diners", "dinersclubinternational": "diners",
    "unionpay": "unionpay", "chinaunionpay": "unionpay", "cup": "unionpay",
    **{k: k for k in ("visa", "discover", "jcb", "maestro", "mir", "troy", "rupay")},
}


def normalise_network(network) -> str:
    """Map any accepted spelling ('MasterCard', 'american express', 'mc') to a canonical key.

    Raises InvalidParameterError for unknown networks — never falls back silently.
    """
    key = "".join(ch for ch in str(network).lower() if ch.isalnum())
    if key not in _CARD_NETWORK_ALIASES:
        raise InvalidParameterError(
            f"Unknown card network {network!r}. Allowed: {', '.join(sorted(CARD_NETWORKS))} "
            f"(aliases: {', '.join(sorted(k for k in _CARD_NETWORK_ALIASES if k not in CARD_NETWORKS))})"
        )
    return _CARD_NETWORK_ALIASES[key]

ISSUERS = {
    "TR": ["Türkbank A.Ş.", "AnadoluFinans", "BosphorusBank", "GüvenFinans", "KırmızıBanka", "Boğaz Finans"],
    "US": ["First National Bank", "Pacific Trust", "American Commerce", "Liberty Bank", "Freedom Financial"],
    "UK": ["Royal Borough Bank", "Crown Finance Trust", "London Clearing Bank", "Imperial Trust", "Commonwealth Bank"],
    "DE": ["Volksbank Nord", "Hamburger Sparkasse", "Berliner Bank", "Rhine Finance", "Saxon Trust"],
    "FR": ["Crédit Parisien", "Banque Nationale", "Société de Crédit", "Paris Finance", "Loire Bank"],
    "RU": ["Народный Банк", "Столичный Банк", "Восточный Кредит", "Русфинанс", "МоскваБанк"],
}

_CREDIT_SCORE_MODELS = ['FICO', 'VantageScore', 'TransUnion', 'Equifax', 'Experian']
_CREDIT_SCORE_TIERS  = ['Exceptional', 'Very Good', 'Good', 'Fair', 'Poor']
_LOAN_TYPES          = ['Personal', 'Mortgage', 'Auto', 'Student', 'Business', 'Home Equity', 'Payday']
_CLAIM_STATUSES      = ['Submitted', 'Under Review', 'Approved', 'Denied', 'Paid', 'Closed', 'Appealed']
_MORTGAGE_TERMS      = [10, 15, 20, 25, 30]

# bban_fmt: list of ('alpha'|'digit'|'alnum', length) segments (BBAN without check digits)
BANK_FORMATS = {
    "TR": {"type": "IBAN", "prefix": "TR", "len": 26, "bban_fmt": [("digit", 22)]},
    # UK/GB: 4-letter bank code + 6-digit sort code + 8-digit account = 18 chars
    "UK": {"type": "IBAN", "prefix": "GB", "len": 22, "bban_fmt": [("alpha", 4), ("digit", 14)]},
    "DE": {"type": "IBAN", "prefix": "DE", "len": 22, "bban_fmt": [("digit", 18)]},
    # FR: 5-digit bank + 5-digit branch + 11-alnum account + 2-digit RIB key = 23 chars
    "FR": {"type": "IBAN", "prefix": "FR", "len": 27, "bban_fmt": [("digit", 10), ("alnum", 11), ("digit", 2)]},
    "US": {"type": "ROUTING", "len": 9},
    "RU": {"type": "BIK", "len": 9},
}



class FinancialGenerator:
    """Financial data with global banking format awareness."""

    @staticmethod
    def _luhn_complete(prefix_digits, total_length):
        """Build a Luhn-valid card number from a prefix."""
        partial = prefix_digits + [random.randrange(10) for _ in range(total_length - len(prefix_digits) - 1)]
        partial.append(luhn_check_digit(partial))
        return "".join(map(str, partial))

    def generate_card_number(self, network="visa"):
        cfg = CARD_NETWORKS[normalise_network(network)]
        lo, hi, width = random.choice(cfg["ranges"])
        prefix = [int(d) for d in str(random.randint(lo, hi)).zfill(width)]
        return self._luhn_complete(prefix, cfg["length"])

    def generate_bank_account(self, locale="TR"):
        l = locale.upper()
        fmt = BANK_FORMATS.get(l, BANK_FORMATS["TR"])
        if fmt["type"] == "IBAN":
            return random_iban(fmt["prefix"])
        if fmt["type"] == "ROUTING":
            r = BankingGenerator.generate_routing_number()
            a = "".join(str(random.randrange(10)) for _ in range(12))
            return f"RT:{r} ACC:{a}"
        if fmt["type"] == "BIK":
            bik = "04" + "".join(str(random.randrange(10)) for _ in range(7))
            acc = "40817" + "".join(str(random.randrange(10)) for _ in range(15))
            return f"BIK:{bik} ACC:{acc}"
        return "ACC-123456789"

    def generate(self, data_type, locale="TR", **kwargs):
        l = locale.upper()
        dt = data_type.lower()
        network = kwargs.get('network', 'visa')

        if dt == 'cardnum':
            return self.generate_card_number(network)

        if dt == 'cardnetwork':
            return random.choice(list(CARD_NETWORKS.keys())).upper()

        if dt == 'cardtype':
            return random.choice(['Credit', 'Debit'])

        if dt == 'cardstatus':
            return random.choice(['Active', 'Blocked', 'Expired'])

        if dt == 'cardcategory':
            return random.choice(['Classic', 'Gold', 'Platinum', 'Business'])

        if dt == 'cvv3':
            return f"{random.randrange(900) + 100}"

        if dt == 'cvv4':
            return f"{random.randrange(9000) + 1000}"

        if dt == 'pin':
            return f"{random.randrange(9000) + 1000}"

        if dt == 'expirymonth':
            return f"{random.randrange(12) + 1:02d}"

        if dt == 'expiryyear':
            yy = datetime.now().year % 100
            return f"{random.randrange(6) + yy}"

        if dt == 'expiry':
            # A live card: expiry month is strictly after the current month, at most 5 years out.
            now = datetime.now()
            m = now.year * 12 + (now.month - 1) + random.randint(1, 60)
            return f"{m % 12 + 1:02d}/{(m // 12) % 100:02d}"

        if dt == 'issuer':
            return random.choice(ISSUERS.get(l, ISSUERS['TR']))

        if dt == 'balance':
            mn, mx = resolve_range(kwargs.get('min'), kwargs.get('max'), 10, 50000)
            # work in cents so rounding can never leave the requested range
            lo, hi = math.ceil(Decimal(str(mn)) * 100), math.floor(Decimal(str(mx)) * 100)
            if lo > hi:
                raise InvalidParameterError(f"balance: no amount with 2 decimals between {mn} and {mx}")
            return f"{Decimal(random.randint(lo, hi)) / 100:.2f}"

        if dt == 'credit_score':
            return random.randrange(551) + 300  # FICO: 300–850

        if dt in ('iban', 'bankaccount'):
            return self.generate_bank_account(locale)

        if dt == 'sepa_qr':
            return self._generate_sepa_qr(locale)
            
        if dt == 'emv_qr_p2p':
            return self._generate_emv_qr_p2p(locale)
            
        if dt == 'emv_qr_atm':
            return self._generate_emv_qr_atm(locale)
            
        if dt == 'emv_qr_pos':
            return self._generate_emv_qr_pos(locale)

        if dt == '3ds_cavv':
            return self.generate_3ds_cavv()

        if dt == '3ds_eci':
            return self.generate_3ds_eci(network)

        if dt == 'credit_score_model':
            return random.choice(_CREDIT_SCORE_MODELS)

        if dt == 'credit_score_tier':
            return random.choice(_CREDIT_SCORE_TIERS)

        if dt == 'credit_limit':
            # Tier distribution: low 500–5k, normal 5k–30k, high 30k–100k
            tier = random.randrange(10)
            if tier <= 3:
                v = 500 + random.randrange(4501)
            elif tier <= 8:
                v = 5000 + random.randrange(25001)
            else:
                v = 30000 + random.randrange(70001)
            return f"{v:.2f}"

        if dt == 'credit_utilization':
            # Weighted toward realistic 0–80% range
            v = round(random.randrange(10001) / 100, 2)  # 0.00–100.00
            return f"{v:.2f}"

        if dt == 'credit_card_issuer_name':
            return random.choice(ISSUERS.get(l, ISSUERS['TR']))

        if dt == 'apr':
            # Realistic APR: 3.99–29.99% for consumer credit
            v = round(3.99 + random.randrange(2601) / 100, 2)
            return f"{v:.2f}"

        if dt == 'loan_type':
            return random.choice(_LOAN_TYPES)

        if dt == 'mortgage_rate':
            # Realistic mortgage rate: 1.50–12.00%
            v = round(1.50 + random.randrange(1051) / 100, 2)
            return f"{v:.2f}"

        if dt == 'mortgage_term':
            return str(random.choice(_MORTGAGE_TERMS))

        if dt == 'premium_amount':
            # Monthly insurance premium: $25–$2,500
            v = round(25 + random.randrange(247601) / 100, 2)
            return f"{v:.2f}"

        if dt == 'deductible':
            # Insurance deductible: $100–$10,000 in round steps
            steps = [100, 250, 500, 750, 1000, 1500, 2000, 2500, 3000, 5000, 7500, 10000]
            v = random.choice(steps)
            return f"{v:.2f}"

        if dt == 'coverage_limit':
            # Coverage limits: $10k–$5M in realistic tiers
            tiers = [10000, 25000, 50000, 100000, 250000, 500000, 1000000, 2000000, 5000000]
            v = random.choice(tiers)
            return f"{v:.2f}"

        if dt == 'claim_status':
            return random.choice(_CLAIM_STATUSES)

        if dt == 'credit_limit_masked':
            # GLBA §501: exact credit limit is NPI — show order of magnitude only
            return '$**,***'

        if dt == 'mortgage_rate_masked':
            # GLBA §501: exact mortgage rate is NPI — mask both integer and decimal parts
            return '**.**%'

        if dt == 'premium_amount_masked':
            # GLBA §501: exact premium is NPI — show currency symbol only
            return '$*,***'

        return "FINANCIAL_DATA"

    def generate_3ds_cavv(self):
        # MOCK LIMITATION: random 20 bytes encoded as base64. A real CAVV is a
        # cryptogram generated by the ACS (Access Control Server) using issuer keys
        # and the transaction's authentication data. Will NOT pass 3DS ARQC/CAVV
        # verification in any real payment authorization flow.
        import secrets
        import base64
        raw = secrets.token_bytes(20)
        return base64.b64encode(raw).decode('utf-8')

    def generate_3ds_eci(self, network="visa"):
        # EMV 3-DS: Mastercard family uses 00/01/02; Visa, Amex, JCB, Discover/Diners,
        # UnionPay and the domestic schemes use 05/06/07.
        net = normalise_network(network)
        if net in ('mastercard', 'maestro'):
            return random.choice(['02', '01', '00'])
        return random.choice(['05', '06', '07'])

    _CURRENCY_CODES = {
        'TR': '949',
        'DE': '978',
        'FR': '978',
        'US': '840',
        'UK': '826',
        'RU': '643'
    }

    # ISO 3166-1 alpha-2 mapping for EMVCo country code field
    _EMV_COUNTRY_CODE = {
        'TR': 'TR', 'DE': 'DE', 'FR': 'FR', 'US': 'US', 'UK': 'GB', 'RU': 'RU',
    }
    # SEPA-zone locales only (EPC QR code is SEPA-specific)
    _SEPA_LOCALE_FALLBACK = {
        'DE': 'DE', 'FR': 'FR', 'UK': 'UK',
        'TR': 'DE', 'US': 'DE', 'RU': 'FR',  # non-SEPA → fallback to SEPA locale
    }

    def _get_emv_locale_data(self, locale: str):
        loc = locale if locale in self._CURRENCY_CODES else 'TR'
        currency = self._CURRENCY_CODES[loc]
        country_code = self._EMV_COUNTRY_CODE.get(loc, loc)
        return loc, currency, country_code

    # EMVCo MPM v1.1 — mandatory data objects: 00, 01 (if static/dynamic), at least one
    # Merchant Account Information template (02–51; templates 26–51 MUST contain sub-ID 00
    # "Globally Unique Identifier"), 52 MCC, 53 currency, 58 country, 59 name, 60 city, 63 CRC.
    _EMV_CITY = {'TR': 'ISTANBUL', 'DE': 'BERLIN', 'FR': 'PARIS', 'US': 'NEW YORK', 'UK': 'LONDON', 'RU': 'MOSCOW'}
    _EMV_GUI = "com.example.mockjutsu"   # reverse-domain GUI (example.com is reserved, RFC 2606)

    @staticmethod
    def _tlv(tag: str, value: str) -> str:
        return f"{tag}{len(value):02d}{value}"

    def _emv_mai(self, account: str) -> str:
        """Merchant Account Information template 26: 00 = GUI (mandatory), 01 = account/merchant id."""
        return self._tlv("26", self._tlv("00", self._EMV_GUI) + self._tlv("01", account))

    def _emv_city(self, loc: str) -> str:
        return self._tlv("60", self._EMV_CITY.get(loc, 'ISTANBUL')[:15])

    def _generate_sepa_qr(self, locale: str) -> str:
        # SEPA QR (EPC QR Code Guideline v2.1) only valid for SEPA-zone IBANs
        sepa_loc = self._SEPA_LOCALE_FALLBACK.get(locale, 'DE')
        names = NAME_POOLS.get(sepa_loc, NAME_POOLS['DE'])
        first_name = random.choice(names[random.choice(['male', 'female'])])
        name = f"{first_name} {random.choice(names['last'])}"

        iban = self.generate_bank_account(sepa_loc)
        bic_cc = {'DE': 'DE', 'FR': 'FR', 'UK': 'GB'}.get(sepa_loc, 'DE')
        bic = f"{''.join(random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ') for _ in range(4))}{bic_cc}2X"
        amount = f"{random.randrange(10, 1000)}.{random.choice(['00', '50'])}"

        # EPC069-12 §3.2: line 10 = structured creditor reference (ISO 11649 'RF…' only),
        # line 11 = unstructured remittance text. Exactly one of the two may be filled.
        if random.random() < 0.5:
            structured, text = BankingGenerator.generate_creditor_ref(), ""
        else:
            structured, text = "", f"INV-{datetime.now().year}-{random.randrange(1000, 9999)}"

        return f"BCD\n002\n1\nSCT\n{bic}\n{name}\n{iban}\nEUR{amount}\n\n{structured}\n{text}\n"

    def _generate_emv_qr_p2p(self, locale: str) -> str:
        loc, currency, country_code = self._get_emv_locale_data(locale)
        names = NAME_POOLS.get(loc, NAME_POOLS['TR'])
        first_name = random.choice(names[random.choice(['male', 'female'])])
        # EMVCo MPM: Merchant Name (59) is "ans" (ASCII) and at most 25 characters.
        name = to_ascii(f"{first_name} {random.choice(names['last'])}")[:25].strip()
        iban = self.generate_bank_account(loc)
        amount = f"{random.randrange(10, 5000)}.{random.choice(['00', '50'])}"

        p00 = "000201"
        p01 = "010211"
        p53 = f"5303{currency}"
        p54 = f"54{len(amount):02d}{amount}"
        p58 = f"5802{country_code}"
        p59 = f"59{len(name):02d}{name}"
        
        p26 = self._emv_mai(iban)
        p52 = "52044829"   # MCC 4829 — money transfer
        payload = f"{p00}{p01}{p26}{p52}{p53}{p54}{p58}{p59}{self._emv_city(loc)}6304"
        crc = _crc16_emvco(payload)
        
        return payload + crc

    def _generate_emv_qr_atm(self, locale: str) -> str:
        loc, currency, country_code = self._get_emv_locale_data(locale)

        p00 = "000201"
        p01 = "010212"
        p53 = f"5303{currency}"
        p58 = f"5802{country_code}"
        
        atm_name = f"ATM {loc}-{random.randrange(1000, 9999)}"
        p59 = f"59{len(atm_name):02d}{atm_name}"
        
        # Terminal ID and Session Token in Tag 62
        tid = f"T{random.randrange(1000000, 9999999)}"
        token = f"TOK{random.randrange(10000000, 99999999)}"
        
        tag62_07 = f"07{len(tid):02d}{tid}"
        tag62_08 = f"08{len(token):02d}{token}"
        tag62_val = f"{tag62_07}{tag62_08}"
        p62 = f"62{len(tag62_val):02d}{tag62_val}"
        
        p26 = self._emv_mai(tid)
        p52 = "52046011"   # MCC 6011 — automated cash disbursement
        payload = f"{p00}{p01}{p26}{p52}{p53}{p58}{p59}{self._emv_city(loc)}{p62}6304"
        crc = _crc16_emvco(payload)
        
        return payload + crc

    def _generate_emv_qr_pos(self, locale: str) -> str:
        loc, currency, country_code = self._get_emv_locale_data(locale)

        p00 = "000201"
        p01 = "010211"

        mcc = f"{random.randrange(5000, 5999)}"
        p52 = f"5204{mcc}"

        p53 = f"5303{currency}"

        amount = f"{random.randrange(10, 1000)}.{random.choice(['00', '25', '50', '75'])}"
        p54 = f"54{len(amount):02d}{amount}"

        p58 = f"5802{country_code}"
        
        names = NAME_POOLS.get(loc, NAME_POOLS['TR'])
        company_suffix = "A.S." if loc == 'TR' else ("GmbH" if loc == 'DE' else ("LLC" if loc == 'US' else "LTD"))
        merch_name = to_ascii(f"{random.choice(names['last']).upper()} {company_suffix}")[:25].strip()
        p59 = f"59{len(merch_name):02d}{merch_name}"
        
        cities = {'TR': 'ISTANBUL', 'DE': 'BERLIN', 'FR': 'PARIS', 'US': 'NEW YORK', 'UK': 'LONDON', 'RU': 'MOSCOW'}
        city = cities.get(loc, 'CAPITAL')[:15]   # EMVCo MPM: Merchant City (60) ≤ 15
        p60 = f"60{len(city):02d}{city}"
        
        # tag 26 merchant identifier
        merch_id = f"{random.randrange(1000000000, 9999999999)}"
        p26 = self._emv_mai(merch_id)
        
        payload = f"{p00}{p01}{p26}{p52}{p53}{p54}{p58}{p59}{p60}6304"
        crc = _crc16_emvco(payload)

        return payload + crc
