"""
mock-jutsu — Core Orchestrator
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)
"""

import random
from datetime import date
import unicodedata

from .masker import apply_mask
from .algorithms import to_ascii
from .errors import InvalidParameterError, UnknownDataTypeError, check_choice
from .params import normalise_locale, validate_params
import re as _re


def _embossed_name(fullname) -> str:
    """Cardholder name as embossed / encoded on a card.

    ISO/IEC 7813 Track 1 name field and EMV tag 5F20 allow 2–26 characters from a
    restricted set: upper-case A–Z, space and . - / '. National letters (Ç Ğ İ Ö Ş Ü, Cyrillic)
    are transliterated (ICAO 9303 table via to_ascii); anything else is dropped.
    """
    name = _re.sub(r"[^A-Z .\-/']", "", to_ascii(str(fullname)).upper())
    name = _re.sub(r" +", " ", name).strip()
    while len(name) > 26 and " " in name:
        name = name.rsplit(" ", 1)[0]
    return name[:26]

_EXPORT_FORMATS = {"json", "csv", "sql"}
_SQL_IDENTIFIER = _re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,62}")
from .generators.identity      import IdentityGenerator
from .generators.financial     import FinancialGenerator
from .generators.communication import CommunicationGenerator
from .generators.meta          import MetaGenerator
from .generators.banking       import BankingGenerator
from .generators.corporate     import CorporateGenerator
from .generators.health        import HealthGenerator
from .generators.commerce      import CommerceGenerator
from .generators.iot           import IoTGenerator
from .generators.barcode       import BarcodeGenerator
from .generators.telecom       import TelecomGenerator
from .generators.financial_markets import FinancialMarketsGenerator
from .generators.crypto            import CryptoGenerator
from .generators.ecommerce         import EcommerceGenerator
from .generators.location          import LocationGenerator
from .generators.social            import SocialGenerator
from .generators.hardware          import HardwareGenerator
from .generators.security          import SecurityGenerator
from .generators.aviation          import AviationGenerator
from .generators.reverse_regex     import ReverseRegexGenerator
from .generators.fido2             import Fido2Generator
from .generators.wallet            import WalletGenerator
from .generators.ai_vector         import AiVectorGenerator
from .generators.oidc              import OidcGenerator
from .generators.bank_statement    import BankStatementGenerator
from .generators.edi               import EdiGenerator
from .generators.event_sourcing    import EventSourcingGenerator
from .generators.telemetry         import TelemetryGenerator
from .generators.crypto_fuzz       import CryptoFuzzGenerator
from .generators.mrz               import MrzGenerator
from .generators.ohlcv             import OhlcvGenerator
from .generators.nmea              import NmeaGenerator
from .generators.prometheus        import PrometheusGenerator
from .generators.gamedev           import GameDevGenerator
from .generators.ubl               import UblGenerator
from .generators.automotive        import AutomotiveGenerator
from .generators.tle               import TleGenerator
from .generators.payments          import PaymentsGenerator
from .generators.cardphysics       import CardPhysicsGenerator
from .generators.communication     import EMAIL_DOMAINS
from .generators.intl_ids          import IntlIdsGenerator
from .generators.compliance        import ComplianceGenerator

_IDENTITY_TYPES = {
    'tckn', 'ykn', 'taxid', 'vkn', 'nationalid', 'ssn', 'nin',
    'inn', 'inn_individual', 'snils',
    'sgk', 'mersis',
    'ein',
    'utr', 'crn', 'paye',
    'ust_id', 'ustid', 'hrb', 'rvn',
    'siren', 'siret', 'tva',
    'ogrn', 'kpp',
    'employer_id', 'insurance_id',
    'firstname', 'lastname', 'fullname', 'patronymic',
    'passport', 'license', 'age', 'gender', 'birthdate',
    'tckn_masked', 'ssn_masked', 'nationality',
    'vat_number',
}

_FINANCIAL_TYPES = {
    'cardnum', 'cardnetwork', 'cardtype', 'cardstatus', 'cvv3', 'cvv4',
    'issuer', 'expiry', 'expirymonth', 'expiryyear', 'pin', 'balance',
    'iban', 'cardcategory', 'credit_score', 'sepa_qr', 'emv_qr_p2p',
    'emv_qr_atm', 'emv_qr_pos', '3ds_cavv', '3ds_eci',
    # Sprint 4 — Financial Extended
    'credit_score_model', 'credit_score_tier', 'credit_limit', 'credit_utilization',
    'credit_card_issuer_name', 'apr', 'loan_type', 'mortgage_rate', 'mortgage_term',
    'premium_amount', 'deductible', 'coverage_limit', 'claim_status',
    # Masked variants (GLBA §501 NPI protection)
    'credit_limit_masked', 'mortgage_rate_masked', 'premium_amount_masked',
}

_COMM_TYPES = {
    'phone', 'phone_country', 'phone_area', 'phone_local',
    'address_city', 'address_street', 'address_full',
    'postalcode', 'plate', 'email',
}

_META_TYPES = {
    'uuid', 'requestid', 'correlationid', 'sessionid', 'idempotencykey',
    'deviceid', 'ipv4', 'ipv6', 'browser_name', 'browser_version',
    'browser_engine', 'useragent', 'timestamp', 'timestamp_iso',
    'clientversion', 'bearertoken', 'signature', 'apppassword',
    'jwt', 'hash', 'mac_address', 'domain', 'url', 'color',
    'api_key', 'totp_code', 'webhook_signature', 'transaction_id',
    'public_ip', 'private_ip',
    # Wave B — Datetime
    'past_date', 'future_date', 'date_between', 'date_this_year', 'date_this_month',
    'time_only', 'past_datetime', 'future_datetime',
    # Wave C — Web
    'slug', 'http_method', 'http_status_code', 'port_number', 'hostname', 'tld', 'uri_path',
}

_REVERSE_REGEX_TYPES = {'reverse_regex'}

_BANKING_TYPES = {
    'swift', 'bic', 'sort_code', 'routing_number', 'bik_code',
    'transaction', 'bank_name', 'sepa_ref', 'creditor_ref',
    'account_type', 'transaction_type', 'transaction_description',
    'ifsc_code', 'bsb_code', 'check_number', 'micr_line',
    'payment_reference', 'wire_routing_number', 'account_number',
    # Masked variants (PCI-DSS v4.0 §3.3 + GLBA §501)
    'account_number_masked', 'micr_line_masked', 'transaction_description_masked',
    'check_number_masked', 'payment_reference_masked',
}

_CORPORATE_TYPES = {
    'company_name', 'job_title', 'occupation', 'jobtitle',
}

_HEALTH_TYPES = {
    'blood_type', 'bloodtype', 'nhs_number', 'nhsnumber',
    'icd10', 'height', 'weight', 'npi', 'bmi',
    'hl7_message', 'fhir_patient', 'dicom_uid',
}

_COMMERCE_TYPES = {
    'currency', 'tax_rate', 'taxrate', 'invoice_number', 'invoicenumber',
    'vin', 'vehicle',
}

_IOT_TYPES = {
    'rfid_uid', 'epc', 'rfid_tag',
    'nfc_uid', 'nfc_atqa', 'nfc_sak', 'ndef_uri', 'ndef_text', 'apdu', 'nfc_tag',
    'ir_nec', 'ir_rc5', 'ir_pronto', 'ir_raw',
    'mqtt_payload', 'lora_packet',
}

_BARCODE_TYPES = {
    'ean13', 'ean8', 'upca', 'isbn13', 'isbn10', 'gs1_128',
}

_TELECOM_TYPES = {
    'imei', 'imei2', 'iccid', 'imsi', 'msisdn',
}

_SECURITIES_TYPES = {
    'isin', 'cusip', 'sedol', 'lei', 'fix_message', 'psd2_consent',
    # Sprint 5 — Financial Markets Extended
    'stock_ticker', 'figi', 'forex_pair', 'forex_rate', 'ric', 'mic',
    'stock_exchange', 'option_contract', 'bond_yield', 'coupon_rate',
    'settlement_date', 'portfolio_id', 'nsin',
    # Masked variant (MiFID II Art. 25)
    'portfolio_id_masked',
}

_CRYPTO_TYPES = {
    'btc_address', 'eth_address', 'crypto_address', 'tx_hash', 'block_hash',
    'mnemonic',
    # Sprint 7 — DeFi / Crypto Extended
    'nft_token_id', 'gas_price', 'gas_limit', 'defi_protocol_name',
    'blockchain_network', 'wallet_label', 'defi_position_type',
    'cryptocurrency_name', 'liquidity_pool_id',
    # Masked variant (FATF Recommendation 16 — Travel Rule)
    'liquidity_pool_id_masked',
}

_COMPLIANCE_TYPES = {
    'policy_number', 'claim_number', 'pep_status', 'aml_risk_rating', 'cdd_level',
    'sar_number', 'ubo_ownership_percentage', 'kyc_document_type',
    'consent_id', 'tpp_id', 'onboarding_method', 'sanctions_hit',
    # Masked variants (BSA §5318(g)(2), GLBA §501, EU 4AMLD/5AMLD, GDPR Art. 7)
    'sar_number_masked', 'policy_number_masked', 'claim_number_masked',
    'ubo_ownership_percentage_masked', 'consent_id_masked',
}

_ECOMMERCE_TYPES = {
    'product_name', 'sku', 'order_id', 'tracking_number', 'category', 'rating',
    'dhl_tracking',
}

_LOCATION_TYPES = {
    'latitude', 'longitude', 'timezone', 'country_code', 'coordinates',
}

_SOCIAL_TYPES = {
    'username', 'hashtag', 'bio', 'handle', 'follower_count',
}

_HARDWARE_TYPES = {
    'track1_data', 'track2_data', 'chip_data', 'pin_block', 'pin_block_fmt3',
}

_CARDPHYSICS_TYPES = {
    'emv_arqc', 'emv_atc', 'emv_iad',
    'iso8583_auth_request', 'iso8583_auth_response', 'iso8583_reversal',
    'atm_session', 'pos_receipt',
}

_CYBERSEC_TYPES = {
    'cef_log', 'x509_cert', 'pcap_hex',
    'password', 'password_hash', 'cve_id',
}

_AVIATION_TYPES = {
    'iata_ticket', 'imo_number', 'pnr_code',
}

_FIDO2_TYPES = {
    'webauthn_credential', 'fido2_assertion',
}

_WALLET_TYPES = {
    'eth_wallet', 'btc_wallet', 'sol_wallet',
}

_AI_VECTOR_TYPES = {
    'ai_embedding', 'ai_vector', 'ai_sparse_vector',
}

_OIDC_TYPES = {
    'oidc_token_set', 'jwks', 'oidc_token',
}

_BANK_STATEMENT_TYPES = {
    'mt940', 'camt053',
}

_EDI_TYPES = {
    'edi_850', 'edifact_orders',
}

_EVENT_SOURCING_TYPES = {
    'event_stream', 'cdc_event',
}

_TELEMETRY_TYPES = {
    'fdr_record', 'drone_telemetry',
}

_CRYPTO_FUZZ_TYPES = {
    'jwt_attack', 'asn1_fuzz',
}

_MRZ_TYPES = {
    'mrz_td3', 'mrz_td1',
}

_OHLCV_TYPES = {
    'ohlcv_candles', 'market_tick',
}

_NMEA_TYPES = {
    'nmea_gpgga', 'nmea_gprmc',
}

_PROMETHEUS_TYPES = {
    'prometheus_metrics', 'openmetrics_snapshot',
}

_GAMEDEV_TYPES = {
    'quaternion', 'navmesh_path',
}

_UBL_TYPES = {
    'ubl_invoice', 'xmldsig',
}

_AUTOMOTIVE_TYPES = {
    'can_frame', 'obd2_response',
}

_TLE_TYPES = {
    'tle_satellite',
}

_PAYMENTS_TYPES = {
    'swift_mt103', 'pain001', 'nacha_ach', 'sepa_mandate', 'fedwire',
}

_INTL_IDS_TYPES = {
    'br_cpf', 'br_cnpj',
    'in_pan', 'in_aadhaar', 'in_gstin', 'in_epic',
    'cn_ric',
    'mx_curp', 'mx_rfc',
    'it_codicefiscale',
    'es_dni', 'es_nie', 'es_ccc',
    'de_idnr', 'de_stnr',
    'pk_cnic',
    'jp_cn', 'jp_in',
    'kr_rrn', 'kr_brn',
    'nl_bsn',
    'pl_pesel',
    'se_personnummer',
    'dk_cpr',
    'fi_hetu',
    'no_fodselsnummer',
    'au_abn', 'au_tfn', 'au_acn',
    'my_nric',
    'th_pin', 'th_tin',
    'sg_uen',
    'za_idnr',
    'ca_bn',
    'nz_ird',
    'ar_cuit', 'ar_dni',
    'cl_rut',
    'co_nit',
    'il_idnr',
    'ro_cnp', 'ro_cui',
    'hr_oib',
    'bg_egn',
    'lt_asmens',
    'ee_ik',
    'pt_cc',
    'eg_tn',
}



# Every data type the public API accepts. generate() rejects anything else.
ALL_TYPES = frozenset().union(
    _IDENTITY_TYPES,
    _FINANCIAL_TYPES,
    _COMM_TYPES,
    _META_TYPES,
    _REVERSE_REGEX_TYPES,
    _BANKING_TYPES,
    _CORPORATE_TYPES,
    _HEALTH_TYPES,
    _COMMERCE_TYPES,
    _IOT_TYPES,
    _BARCODE_TYPES,
    _TELECOM_TYPES,
    _SECURITIES_TYPES,
    _CRYPTO_TYPES,
    _COMPLIANCE_TYPES,
    _ECOMMERCE_TYPES,
    _LOCATION_TYPES,
    _SOCIAL_TYPES,
    _HARDWARE_TYPES,
    _CARDPHYSICS_TYPES,
    _CYBERSEC_TYPES,
    _AVIATION_TYPES,
    _FIDO2_TYPES,
    _WALLET_TYPES,
    _AI_VECTOR_TYPES,
    _OIDC_TYPES,
    _BANK_STATEMENT_TYPES,
    _EDI_TYPES,
    _EVENT_SOURCING_TYPES,
    _TELEMETRY_TYPES,
    _CRYPTO_FUZZ_TYPES,
    _MRZ_TYPES,
    _OHLCV_TYPES,
    _NMEA_TYPES,
    _PROMETHEUS_TYPES,
    _GAMEDEV_TYPES,
    _UBL_TYPES,
    _AUTOMOTIVE_TYPES,
    _TLE_TYPES,
    _PAYMENTS_TYPES,
    _INTL_IDS_TYPES,
    {'apppassword', 'cardowner'},
)


class MockJutsuCore:
    """Master orchestrator — 6 locales, 182 data types."""

    def __init__(self, locale='TR'):
        self.locale     = normalise_locale(locale)
        self.identity   = IdentityGenerator()
        self.financial  = FinancialGenerator()
        self.comm       = CommunicationGenerator()
        self.meta       = MetaGenerator()
        self.banking    = BankingGenerator()
        self.corporate  = CorporateGenerator()
        self.health     = HealthGenerator()
        self.commerce   = CommerceGenerator()
        self.iot        = IoTGenerator()
        self.barcode    = BarcodeGenerator()
        self.telecom    = TelecomGenerator()
        self.securities = FinancialMarketsGenerator()
        self.crypto     = CryptoGenerator()
        self.ecommerce  = EcommerceGenerator()
        self.location   = LocationGenerator()
        self.social     = SocialGenerator()
        self.hardware   = HardwareGenerator()
        self.cybersec   = SecurityGenerator()
        self.aviation       = AviationGenerator()
        self.reverse_regex  = ReverseRegexGenerator()
        self.fido2          = Fido2Generator()
        self.wallet         = WalletGenerator()
        self.ai_vector      = AiVectorGenerator()
        self.oidc           = OidcGenerator()
        self.bank_statement = BankStatementGenerator()
        self.edi            = EdiGenerator()
        self.event_sourcing = EventSourcingGenerator()
        self.telemetry      = TelemetryGenerator()
        self.crypto_fuzz    = CryptoFuzzGenerator()
        self.mrz            = MrzGenerator()
        self.ohlcv          = OhlcvGenerator()
        self.nmea           = NmeaGenerator()
        self.prometheus     = PrometheusGenerator()
        self.gamedev        = GameDevGenerator()
        self.ubl            = UblGenerator()
        self.automotive     = AutomotiveGenerator()
        self.tle            = TleGenerator()
        self.payments       = PaymentsGenerator()
        self.cardphysics    = CardPhysicsGenerator()
        self.intl_ids       = IntlIdsGenerator()
        self.compliance     = ComplianceGenerator()

    # ── Single value ────────────────────────────────────────────────────────────

    def generate(self, data_type, **kwargs):
        if not data_type:
            raise UnknownDataTypeError("Missing data type. Run 'mockjutsu list' to see all types.")
        dt     = str(data_type).lower().strip()
        if dt not in ALL_TYPES:
            raise UnknownDataTypeError(f"Unknown data type '{dt}'. Run 'mockjutsu list' to see all types.")
        locale = normalise_locale(kwargs.pop('locale', self.locale))
        prefix = str(kwargs.pop('prefix', ''))
        mask   = bool(kwargs.pop('mask', False))
        validate_params(dt, kwargs)

        result = ""
        if dt == 'apppassword':
            result = self.meta.generate(dt, **kwargs)
        elif dt == 'cardowner':
            result = _embossed_name(self.identity.generate('fullname', locale=locale, **kwargs))
        elif dt in _IDENTITY_TYPES:
            result = self.identity.generate(dt, locale=locale, **kwargs)
        elif dt in _FINANCIAL_TYPES:
            result = self.financial.generate(dt, locale=locale, **kwargs)
        elif dt in _COMM_TYPES:
            result = self.comm.generate(dt, locale=locale, **kwargs)
        elif dt in _META_TYPES:
            result = self.meta.generate(dt, locale=locale, **kwargs)
        elif dt in _BANKING_TYPES:
            result = self.banking.generate(dt, locale=locale, **kwargs)
        elif dt in _CORPORATE_TYPES:
            result = self.corporate.generate(dt, locale=locale, **kwargs)
        elif dt in _HEALTH_TYPES:
            result = self.health.generate(dt, locale=locale, **kwargs)
        elif dt in _COMMERCE_TYPES:
            result = self.commerce.generate(dt, locale=locale, **kwargs)
        elif dt in _IOT_TYPES:
            result = self.iot.generate(dt, locale=locale, **kwargs)
        elif dt in _BARCODE_TYPES:
            result = self.barcode.generate(dt, locale=locale, **kwargs)
        elif dt in _TELECOM_TYPES:
            result = self.telecom.generate(dt, locale=locale, **kwargs)
        elif dt in _SECURITIES_TYPES:
            result = self.securities.generate(dt, locale=locale, **kwargs)
        elif dt in _CRYPTO_TYPES:
            result = self.crypto.generate(dt, **kwargs)
        elif dt in _ECOMMERCE_TYPES:
            result = self.ecommerce.generate(dt, **kwargs)
        elif dt in _LOCATION_TYPES:
            result = self.location.generate(dt, locale=locale, **kwargs)
        elif dt in _SOCIAL_TYPES:
            result = self.social.generate(dt, **kwargs)
        elif dt in _HARDWARE_TYPES:
            result = self.hardware.generate(dt, locale=locale, **kwargs)
        elif dt in _CYBERSEC_TYPES:
            result = self.cybersec.generate(dt, **kwargs)
        elif dt in _AVIATION_TYPES:
            result = self.aviation.generate(dt, **kwargs)
        elif dt in _REVERSE_REGEX_TYPES:
            result = self.reverse_regex.generate(dt, **kwargs)
        elif dt in _FIDO2_TYPES:
            result = self.fido2.generate(dt, **kwargs)
        elif dt in _WALLET_TYPES:
            result = self.wallet.generate(dt, **kwargs)
        elif dt in _AI_VECTOR_TYPES:
            result = self.ai_vector.generate(dt, **kwargs)
        elif dt in _OIDC_TYPES:
            result = self.oidc.generate(dt, **kwargs)
        elif dt in _BANK_STATEMENT_TYPES:
            result = self.bank_statement.generate(dt, locale=locale, **kwargs)
        elif dt in _EDI_TYPES:
            result = self.edi.generate(dt, **kwargs)
        elif dt in _EVENT_SOURCING_TYPES:
            result = self.event_sourcing.generate(dt, **kwargs)
        elif dt in _TELEMETRY_TYPES:
            result = self.telemetry.generate(dt, **kwargs)
        elif dt in _CRYPTO_FUZZ_TYPES:
            result = self.crypto_fuzz.generate(dt, **kwargs)
        elif dt in _MRZ_TYPES:
            result = self.mrz.generate(dt, locale=locale, **kwargs)
        elif dt in _OHLCV_TYPES:
            result = self.ohlcv.generate(dt, **kwargs)
        elif dt in _NMEA_TYPES:
            result = self.nmea.generate(dt, **kwargs)
        elif dt in _PROMETHEUS_TYPES:
            result = self.prometheus.generate(dt, **kwargs)
        elif dt in _GAMEDEV_TYPES:
            result = self.gamedev.generate(dt, **kwargs)
        elif dt in _UBL_TYPES:
            result = self.ubl.generate(dt, **kwargs)
        elif dt in _AUTOMOTIVE_TYPES:
            result = self.automotive.generate(dt, **kwargs)
        elif dt in _TLE_TYPES:
            result = self.tle.generate(dt, **kwargs)
        elif dt in _PAYMENTS_TYPES:
            result = self.payments.generate(dt, locale=locale, **kwargs)
        elif dt in _CARDPHYSICS_TYPES:
            result = self.cardphysics.generate(dt, locale=locale, **kwargs)
        elif dt in _INTL_IDS_TYPES:
            result = self.intl_ids.generate(dt, **kwargs)
        elif dt in _COMPLIANCE_TYPES:
            result = self.compliance.generate(dt, locale=locale, **kwargs)
        else:  # pragma: no cover — ALL_TYPES and this dispatch table must stay in sync
            raise UnknownDataTypeError(f"Data type '{dt}' is registered but has no dispatcher")

        if result is None:  # a registered type that its generator does not implement
            raise UnknownDataTypeError(f"Data type '{dt}' is registered but not implemented")

        if prefix:
            result = f"{prefix}{result}"

        if mask:
            result = apply_mask(dt, str(result))

        return result

    # ── Bulk ────────────────────────────────────────────────────────────────────

    def bulk(self, data_type, count=10, **kwargs):
        """Generate a list of values for the same data type."""
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise InvalidParameterError(f"count must be a non-negative integer, got {count!r}")
        return [self.generate(data_type, **kwargs) for _ in range(count)]

    # ── Template ────────────────────────────────────────────────────────────────

    def template(self, schema, count=10, locale='TR'):
        """Generate structured records from a schema.

        schema accepts:
          - dict:        {field_name: data_type}  — custom field names
          - list/tuple:  [data_type, ...]          — field name equals type name
        """
        loc = normalise_locale(locale)
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise InvalidParameterError(f"count must be a non-negative integer, got {count!r}")
        if isinstance(schema, (list, tuple)):
            schema = {t: t for t in schema}
        for field, dt in schema.items():   # fail before generating anything
            if str(dt).lower().strip() not in ALL_TYPES:
                raise UnknownDataTypeError(f"Unknown data type '{dt}' for field '{field}'")
        return [
            {key: self.generate(dt, locale=loc) for key, dt in schema.items()}
            for _ in range(count)
        ]

    # ── Profile ─────────────────────────────────────────────────────────────────

    def profile(self, locale='TR'):
        """Generate a complete, consistent person profile for a given locale."""
        l      = normalise_locale(locale)
        gender = random.choice(['male', 'female'])
        fn     = self.identity.generate('firstname', locale=l, gender=gender)
        ln     = self.identity.generate('lastname',  locale=l, gender=gender)

        # Build locale-aware email from name
        fn_norm = self._normalize_name(fn)
        ln_norm = self._normalize_name(ln)
        sep     = random.choice(['', '.', '_'])
        num     = str(random.randint(1, 999)) if random.random() > 0.5 else ''
        domain  = random.choice(EMAIL_DOMAINS.get(l, EMAIL_DOMAINS["TR"]))
        email   = f"{fn_norm}{sep}{ln_norm}{num}@{domain}"

        fullname = (
            f"{fn} {self.identity.generate('patronymic', locale=l, gender=gender)} {ln}"
            if l == 'RU' else f"{fn} {ln}"
        )

        # National IDs that encode sex or birth date must agree with the profile.
        birthdate = self.identity.generate('birthdate')
        born      = date.fromisoformat(birthdate)
        if l == 'FR':
            nationalid = self.identity.generate_fr_nir(gender, born)
        elif l == 'RU':
            nationalid = self.identity.generate_ru_passport(born)
        else:
            nationalid = self.identity.generate('nationalid', locale=l)

        return {
            "id":         str(self.meta.generate('uuid')),
            "firstname":  fn,
            "lastname":   ln,
            "fullname":   fullname,
            "gender":     gender[0].upper(),
            "birthdate":  birthdate,
            "nationalid": nationalid,
            "phone":      self.comm.generate('phone', locale=l),
            "email":      email,
            "address":    self.comm.generate('address_full', locale=l),
            "iban":       self.financial.generate('iban', locale=l),
        }

    # ── Company ─────────────────────────────────────────────────────────────────

    def company(self, locale='TR'):
        """Generate a complete company profile for a given locale."""
        l = normalise_locale(locale)

        # Registration number, tax number, BIC and IBAN describe the same company and bank.
        tax_id = self.identity.generate('taxid', locale=l)
        if l == 'TR':
            employer_id = self.identity.generate_tr_mersis(tax_id)
        elif l == 'FR':
            employer_id = self.identity.generate_fr_siret(tax_id)
        elif l == 'RU':
            region      = random.randint(1, 79)
            tax_id      = self.identity.generate_ru_inn_corporate(region)
            employer_id = self.identity.generate_ru_ogrn(region)
        else:
            employer_id = self.identity.generate('employer_id', locale=l)
        if l in ('US', 'RU'):   # no IBAN (US) or no verifiable bank-code table (RU)
            bic, iban = self.banking.generate('swift', locale=l), self.financial.generate('iban', locale=l)
        else:
            bic, iban = self.banking.generate_bic_iban(l)
        return {
            "id":          str(self.meta.generate('uuid')),
            "name":        self.corporate.generate('company_name', locale=l),
            "employer_id": employer_id,
            "tax_id":      tax_id,
            "iban":        iban,
            "bic":         bic,
            "phone":       self.comm.generate('phone',        locale=l),
            "address":     self.comm.generate('address_full', locale=l),
        }

    # ── Export ──────────────────────────────────────────────────────────────────

    def export(self, schema: dict, count=10, format='json', locale='TR', table='records', records=None,
               excel_safe=False):
        """Export generated records as JSON, CSV, or SQL INSERT statements.

        Nested values become JSON text in CSV/SQL. ``excel_safe`` puts an apostrophe in front of CSV
        text starting with = + - @ so that a spreadsheet shows it instead of running it as a formula.
        """
        import json
        if records is None:
            records = self.template(schema, count=count, locale=locale)

        fmt = str(format).lower()
        check_choice('format', fmt, _EXPORT_FORMATS, 'export')

        if fmt == 'json':
            return json.dumps(records, ensure_ascii=False, indent=2)

        if fmt == 'csv':
            # RFC 4180 quoting (embedded quotes doubled, CR/LF and commas quoted) via stdlib csv.
            import csv
            import io
            if not records:
                return ''
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=list(records[0].keys()), lineterminator='\n')
            writer.writeheader()
            writer.writerows({k: _csv_cell(v, excel_safe) for k, v in r.items()} for r in records)
            return buf.getvalue().rstrip('\n')

        # fmt == 'sql'
        if not records:
            return ''
        headers = list(records[0].keys())
        # Column names that start with a digit (type 3ds_eci) become SQL delimited identifiers.
        headers = [f'"{h}"' if _SQL_IDENTIFIER.fullmatch(f"_{h}") and h[0].isdigit() else h for h in headers]
        for ident in [table, *(h for h in headers if not h.startswith('"') or not h[1:2].isdigit())]:
            if not _SQL_IDENTIFIER.fullmatch(str(ident)):
                raise InvalidParameterError(
                    f"Invalid SQL identifier {ident!r}: use letters, digits and '_' only "
                    "(must not start with a digit)")
        col_list = ', '.join(headers)
        rows = []
        for row in records:
            vals = [_sql_literal(v) for v in row.values()]
            rows.append(f"  ({', '.join(vals)})")
        return f"INSERT INTO {table} ({col_list}) VALUES\n" + ',\n'.join(rows) + ';'

    def masker(self, type_name: str, value: str) -> str:
        """Validate *value* for *type_name* and return its masked form.

        Returns the regulation-compliant masked string if the value is valid,
        or "No Valid Data" if validation fails.
        Types without a registered validator are masked directly (no validation).

        Example:
            jutsu.masker("tckn", "25123456794")  # → "25*******94"
            jutsu.masker("tckn", "99999")         # → "No Valid Data"
        """
        from .validators import validate
        from .masker import apply_mask

        is_valid, _ = validate(type_name, str(value))
        if is_valid is False:
            return "No Valid Data"
        return apply_mask(type_name, str(value))

    # ── Internal ─────────────────────────────────────────────────────────────────

    @staticmethod
    def _normalize_name(s):
        """Lowercase + remove diacritics + remove non-ASCII for email use."""
        return ''.join(c for c in to_ascii(s).lower() if c.isalnum())


def _flat(v):
    """Nested values as JSON text; everything else unchanged."""
    import json
    return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list, tuple)) else v


def _csv_cell(v, excel_safe=False):
    v = _flat(v)
    if isinstance(v, bool):
        return 'true' if v else 'false'
    return "'" + v if excel_safe and isinstance(v, str) and v[:1] in ('=', '+', '-', '@', '\t', '\r') else v


def _sql_literal(v):
    v = _flat(v)
    if v is None:
        return 'NULL'
    if isinstance(v, bool):
        return 'TRUE' if v else 'FALSE'
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


jutsu = MockJutsuCore()
