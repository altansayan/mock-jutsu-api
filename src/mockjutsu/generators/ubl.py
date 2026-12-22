"""
mock-jutsu — UBL 2.1 E-Invoice and W3C XMLDSig Generator
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)

Supported types:
  ubl_invoice — OASIS UBL 2.1 Invoice XML (Turkey GIB e-fatura compatible).
                Random line items with consistent amounts: net + tax = gross.
                Fields: ID, UUID, IssueDate, InvoiceTypeCode, CurrencyCode,
                        AccountingSupplierParty, AccountingCustomerParty,
                        TaxTotal (KDV), LegalMonetaryTotal, InvoiceLine(s).
                Returns JSON with 'xml' (raw XML string) + parsed metadata.
  xmldsig     — W3C XML Digital Signature (XMLDSig) enveloped structure.
                Algorithms: RSA-SHA256 signature, SHA-256 digest, C14N canonicalization.
                DigestValue = 32 random bytes (SHA-256 size) → Base64 (44 chars).
                SignatureValue = 256 random bytes (RSA-2048 size) → Base64 (344 chars).
                Returns JSON with 'xml' (raw XML) + parsed metadata.

Zero external dependencies: base64, datetime, json, random, uuid (stdlib only).
"""

from mockjutsu.errors import UnknownDataTypeError
import base64
import datetime
import json
import random
import uuid

from mockjutsu.generators.identity import IdentityGenerator

# ── Constants ─────────────────────────────────────────────────────────────────

# GİB UBL-TR 1.2.1 schematron (InvoiceTypeCodeList); each type carries the elements it requires:
# IADE → BillingReference, TEVKIFAT → WithholdingTaxTotal, ISTISNA → 0 % + TaxExemptionReasonCode.
_INVOICE_TYPES = ['SATIS', 'IADE', 'TEVKIFAT', 'ISTISNA']
_CURRENCIES    = ['TRY', 'EUR', 'USD', 'GBP']
_TAX_RATES     = [1, 10, 20]   # Turkish VAT rates in force since 2023-07-10
_WITHHOLDING   = [('603', 70), ('606', 90), ('612', 90), ('624', 20)]   # WithholdingTaxTypeWithPercent
_EXEMPTION     = ('350', 'Diğerleri')

_PRODUCT_NAMES = [
    'Yazilim Lisansi', 'Danismanlik Hizmeti', 'Donanim Ekipmani',
    'Egitim Hizmeti', 'Teknik Destek', 'Proje Yonetimi',
    'Network Altyapisi', 'Bulut Depolama', 'API Entegrasyonu',
    'Sistem Kurulumu',
]
_UNIT_CODES = ['C62', 'HUR', 'MTR', 'KGM', 'LTR', 'SET', 'MON']

# W3C XMLDSig algorithm URIs
_C14N_ALGO    = 'http://www.w3.org/TR/2001/REC-xml-c14n-20010315'
_SIG_ALGO     = 'http://www.w3.org/2001/04/xmldsig-more#rsa-sha256'
_DIGEST_ALGO  = 'http://www.w3.org/2001/04/xmlenc#sha256'
_ENV_ALGO     = 'http://www.w3.org/2000/09/xmldsig#enveloped-signature'


# ── Helpers ───────────────────────────────────────────────────────────────────

def _b64(n_bytes: int) -> str:
    return base64.b64encode(random.randbytes(n_bytes)).decode()


def _mock_x509_der() -> bytes:
    """Minimal structurally-plausible X.509 DER mock (not cryptographically valid).
    Starts with proper ASN.1 SEQUENCE header and embeds sha256WithRSAEncryption OID.
    """
    # OID 1.2.840.113549.1.1.11 = sha256WithRSAEncryption
    oid_sha256_rsa = bytes([0x06, 0x09, 0x2a, 0x86, 0x48, 0x86, 0xf7, 0x0d, 0x01, 0x01, 0x0b, 0x05, 0x00])
    serial = random.randbytes(16)
    pad_tbs = random.randbytes(800)
    pad_sig = random.randbytes(256)
    tbs = (
        bytes([0xa0, 0x03, 0x02, 0x01, 0x02]) +   # version = 2 (v3)
        bytes([0x02, len(serial)]) + serial +       # serialNumber
        oid_sha256_rsa +
        pad_tbs
    )
    tbs_seq = bytes([0x30, 0x82]) + len(tbs).to_bytes(2, 'big') + tbs
    cert = tbs_seq + oid_sha256_rsa + bytes([0x03, 0x82]) + len(pad_sig).to_bytes(2, 'big') + pad_sig
    return bytes([0x30, 0x82]) + len(cert).to_bytes(2, 'big') + cert


# ── UBL 2.1 Invoice ──────────────────────────────────────────────────────────

def _gib_invoice_id(year: int) -> str:
    """GİB invoice number: 3 alphanumerics + year + 9-digit sequence, e.g. ABC2009123456789."""
    unit = ''.join(random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ') for _ in range(3))
    return f"{unit}{year}{random.randint(1, 999999999):09d}"


def _party_address() -> str:
    return ('      <cac:PostalAddress>\n'
            '        <cbc:StreetName>Örnek Sokak</cbc:StreetName>\n'
            f'        <cbc:BuildingNumber>{random.randint(1, 200)}</cbc:BuildingNumber>\n'
            '        <cbc:CitySubdivisionName>Kadıköy</cbc:CitySubdivisionName>\n'
            '        <cbc:CityName>İstanbul</cbc:CityName>\n'
            '        <cac:Country><cbc:Name>Türkiye</cbc:Name></cac:Country>\n'
            '      </cac:PostalAddress>\n')


def generate_ubl_invoice() -> str:
    """
    OASIS UBL 2.1 Invoice XML following the GİB UBL-TR 1.2 e-fatura rules (unsigned).

    Amounts:
      tax_amount     = round(net_amount × tax_rate / 100, 2)
      gross_amount   = round(net_amount + tax_amount, 2)
      payable_amount = gross_amount − withholding_amount (0 unless TEVKIFAT)
    """
    now          = datetime.datetime.now(datetime.timezone.utc)
    invoice_id   = _gib_invoice_id(now.year)
    invoice_uuid = str(uuid.uuid4()).upper()
    issue_date   = now.strftime('%Y-%m-%d')
    issue_time   = now.strftime('%H:%M:%S')

    invoice_type = random.choice(_INVOICE_TYPES)
    # Returns are only allowed under TEMELFATURA (or sector profiles).
    profile_id   = 'TEMELFATURA' if invoice_type == 'IADE' else random.choice(['TEMELFATURA', 'TICARIFATURA'])
    currency     = random.choice(_CURRENCIES)
    tax_rate     = 0 if invoice_type == 'ISTISNA' else random.choice(_TAX_RATES)

    lines = []
    for i in range(1, random.randint(1, 5) + 1):
        qty        = random.randint(1, 100)
        unit_price = round(random.uniform(10.0, 5000.0), 2)
        lines.append({
            'id':         i,
            'qty':        qty,
            'unit_code':  random.choice(_UNIT_CODES),
            'unit_price': unit_price,
            'line_total': round(qty * unit_price, 2),
            'name':       random.choice(_PRODUCT_NAMES),
        })

    net_amount   = round(sum(l['line_total'] for l in lines), 2)
    tax_amount   = round(net_amount * tax_rate / 100, 2)
    gross_amount = round(net_amount + tax_amount, 2)
    withheld     = 0.0

    supplier_vkn  = IdentityGenerator.generate_tr_vkn()
    customer_tckn = IdentityGenerator.generate_tr_id()

    def money(tag: str, amount: float) -> str:
        return f'<cbc:{tag} currencyID="{currency}">{amount:.2f}</cbc:{tag}>'

    billing = ''
    if invoice_type == 'IADE':
        original = now - datetime.timedelta(days=random.randint(1, 60))
        billing = (
            '  <cac:BillingReference>\n'
            '    <cac:InvoiceDocumentReference>\n'
            f'      <cbc:ID>{_gib_invoice_id(original.year)}</cbc:ID>\n'
            f'      <cbc:IssueDate>{original:%Y-%m-%d}</cbc:IssueDate>\n'
            '      <cbc:DocumentTypeCode>IADE</cbc:DocumentTypeCode>\n'
            '    </cac:InvoiceDocumentReference>\n'
            '  </cac:BillingReference>\n')

    exchange = ''
    if currency != 'TRY':
        exchange = (
            '  <cac:PricingExchangeRate>\n'
            f'    <cbc:SourceCurrencyCode>{currency}</cbc:SourceCurrencyCode>\n'
            '    <cbc:TargetCurrencyCode>TRY</cbc:TargetCurrencyCode>\n'
            f'    <cbc:CalculationRate>{random.uniform(30.0, 70.0):.4f}</cbc:CalculationRate>\n'
            '  </cac:PricingExchangeRate>\n')

    exemption = ''
    if invoice_type == 'ISTISNA':
        exemption = (f'        <cbc:TaxExemptionReasonCode>{_EXEMPTION[0]}</cbc:TaxExemptionReasonCode>\n'
                     f'        <cbc:TaxExemptionReason>{_EXEMPTION[1]}</cbc:TaxExemptionReason>\n')

    withholding = ''
    if invoice_type == 'TEVKIFAT':
        code, percent = random.choice(_WITHHOLDING)
        withheld = round(tax_amount * percent / 100, 2)
        withholding = (
            '  <cac:WithholdingTaxTotal>\n'
            f'    {money("TaxAmount", withheld)}\n'
            '    <cac:TaxSubtotal>\n'
            f'      {money("TaxableAmount", tax_amount)}\n'
            f'      {money("TaxAmount", withheld)}\n'
            f'      <cbc:Percent>{percent}</cbc:Percent>\n'
            '      <cac:TaxCategory>\n'
            f'        <cac:TaxScheme><cbc:TaxTypeCode>{code}</cbc:TaxTypeCode></cac:TaxScheme>\n'
            '      </cac:TaxCategory>\n'
            '    </cac:TaxSubtotal>\n'
            '  </cac:WithholdingTaxTotal>\n')
    payable_amount = round(gross_amount - withheld, 2)

    line_blocks = ''.join(
        f'  <cac:InvoiceLine>\n'
        f'    <cbc:ID>{l["id"]}</cbc:ID>\n'
        f'    <cbc:InvoicedQuantity unitCode="{l["unit_code"]}">{l["qty"]}</cbc:InvoicedQuantity>\n'
        f'    {money("LineExtensionAmount", l["line_total"])}\n'
        f'    <cac:Item><cbc:Name>{l["name"]}</cbc:Name></cac:Item>\n'
        f'    <cac:Price>{money("PriceAmount", l["unit_price"])}</cac:Price>\n'
        f'  </cac:InvoiceLine>\n'
        for l in lines)

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"\n'
        '  xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"\n'
        '  xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"\n'
        '  xmlns:ext="urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"\n'
        '  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
        '  <ext:UBLExtensions><ext:UBLExtension><ext:ExtensionContent><mj:Unsigned xmlns:mj="urn:mockjutsu:unsigned"/></ext:ExtensionContent></ext:UBLExtension></ext:UBLExtensions>\n'
        '  <cbc:UBLVersionID>2.1</cbc:UBLVersionID>\n'
        '  <cbc:CustomizationID>TR1.2</cbc:CustomizationID>\n'
        f'  <cbc:ProfileID>{profile_id}</cbc:ProfileID>\n'
        f'  <cbc:ID>{invoice_id}</cbc:ID>\n'
        '  <cbc:CopyIndicator>false</cbc:CopyIndicator>\n'
        f'  <cbc:UUID>{invoice_uuid}</cbc:UUID>\n'
        f'  <cbc:IssueDate>{issue_date}</cbc:IssueDate>\n'
        f'  <cbc:IssueTime>{issue_time}</cbc:IssueTime>\n'
        f'  <cbc:InvoiceTypeCode>{invoice_type}</cbc:InvoiceTypeCode>\n'
        f'  <cbc:DocumentCurrencyCode>{currency}</cbc:DocumentCurrencyCode>\n'
        f'  <cbc:LineCountNumeric>{len(lines)}</cbc:LineCountNumeric>\n'
        + billing +
        '  <cac:Signature>\n'
        f'    <cbc:ID schemeID="VKN_TCKN">{supplier_vkn}</cbc:ID>\n'
        '    <cac:SignatoryParty>\n'
        f'      <cac:PartyIdentification><cbc:ID schemeID="VKN">{supplier_vkn}</cbc:ID></cac:PartyIdentification>\n'
        + _party_address() +
        '    </cac:SignatoryParty>\n'
        '    <cac:DigitalSignatureAttachment>\n'
        '      <cac:ExternalReference><cbc:URI>#Signature</cbc:URI></cac:ExternalReference>\n'
        '    </cac:DigitalSignatureAttachment>\n'
        '  </cac:Signature>\n'
        '  <cac:AccountingSupplierParty>\n'
        '    <cac:Party>\n'
        f'      <cac:PartyIdentification><cbc:ID schemeID="VKN">{supplier_vkn}</cbc:ID></cac:PartyIdentification>\n'
        '      <cac:PartyName><cbc:Name>Mock Jutsu Örnek A.Ş.</cbc:Name></cac:PartyName>\n'
        + _party_address() +
        '      <cac:PartyTaxScheme><cac:TaxScheme><cbc:Name>Kadıköy</cbc:Name></cac:TaxScheme></cac:PartyTaxScheme>\n'
        '    </cac:Party>\n'
        '  </cac:AccountingSupplierParty>\n'
        '  <cac:AccountingCustomerParty>\n'
        '    <cac:Party>\n'
        f'      <cac:PartyIdentification><cbc:ID schemeID="TCKN">{customer_tckn}</cbc:ID></cac:PartyIdentification>\n'
        + _party_address() +
        '      <cac:Person><cbc:FirstName>Deneme</cbc:FirstName><cbc:FamilyName>Alıcı</cbc:FamilyName></cac:Person>\n'
        '    </cac:Party>\n'
        '  </cac:AccountingCustomerParty>\n'
        + exchange +
        '  <cac:TaxTotal>\n'
        f'    {money("TaxAmount", tax_amount)}\n'
        '    <cac:TaxSubtotal>\n'
        f'      {money("TaxableAmount", net_amount)}\n'
        f'      {money("TaxAmount", tax_amount)}\n'
        f'      <cbc:Percent>{tax_rate}</cbc:Percent>\n'
        '      <cac:TaxCategory>\n'
        + exemption +
        '        <cac:TaxScheme><cbc:Name>KDV</cbc:Name><cbc:TaxTypeCode>0015</cbc:TaxTypeCode></cac:TaxScheme>\n'
        '      </cac:TaxCategory>\n'
        '    </cac:TaxSubtotal>\n'
        '  </cac:TaxTotal>\n'
        + withholding +
        '  <cac:LegalMonetaryTotal>\n'
        f'    {money("LineExtensionAmount", net_amount)}\n'
        f'    {money("TaxExclusiveAmount", net_amount)}\n'
        f'    {money("TaxInclusiveAmount", gross_amount)}\n'
        f'    {money("PayableAmount", payable_amount)}\n'
        '  </cac:LegalMonetaryTotal>\n'
        + line_blocks +
        '</Invoice>'
    )

    return json.dumps({
        'xml':                xml,
        'invoice_id':         invoice_id,
        'uuid':               invoice_uuid,
        'issue_date':         issue_date,
        'currency':           currency,
        'profile_id':         profile_id,
        'invoice_type':       invoice_type,
        'tax_rate':           tax_rate,
        'net_amount':         net_amount,
        'tax_amount':         tax_amount,
        'gross_amount':       gross_amount,
        'withholding_amount': withheld,
        'payable_amount':     payable_amount,
        'line_count':         len(lines),
        'ubl_version':        '2.1',
    }, ensure_ascii=False)


# ── W3C XMLDSig ───────────────────────────────────────────────────────────────

def generate_xmldsig() -> str:
    """
    W3C XML Digital Signature (XMLDSig) enveloped structure.

    Structural invariants:
      digest_value    = base64(32 random bytes)   → 44 chars (SHA-256 output size)
      signature_value = base64(256 random bytes)  → 344 chars (RSA-2048 output size)
      x509_cert       = base64(512 random bytes)  → simulated DER-encoded certificate
    """
    sig_id  = f"Signature-{uuid.uuid4().hex[:8].upper()}"
    ref_id  = f"Reference-{uuid.uuid4().hex[:8].upper()}"

    digest_value    = _b64(32)    # SHA-256 = 32 bytes → 44 Base64 chars
    signature_value = _b64(256)   # RSA-2048 = 256 bytes → 344 Base64 chars
    x509_cert       = base64.b64encode(_mock_x509_der()).decode()  # ASN.1 DER mock

    xml = (
        f'<ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#" Id="{sig_id}">\n'
        f'  <ds:SignedInfo>\n'
        f'    <ds:CanonicalizationMethod Algorithm="{_C14N_ALGO}"/>\n'
        f'    <ds:SignatureMethod Algorithm="{_SIG_ALGO}"/>\n'
        f'    <ds:Reference Id="{ref_id}" URI="">\n'
        f'      <ds:Transforms>\n'
        f'        <ds:Transform Algorithm="{_ENV_ALGO}"/>\n'
        f'      </ds:Transforms>\n'
        f'      <ds:DigestMethod Algorithm="{_DIGEST_ALGO}"/>\n'
        f'      <ds:DigestValue>{digest_value}</ds:DigestValue>\n'
        f'    </ds:Reference>\n'
        f'  </ds:SignedInfo>\n'
        f'  <ds:SignatureValue Id="SignatureValue">{signature_value}</ds:SignatureValue>\n'
        f'  <ds:KeyInfo>\n'
        f'    <ds:X509Data>\n'
        f'      <ds:X509Certificate>{x509_cert}</ds:X509Certificate>\n'
        f'    </ds:X509Data>\n'
        f'  </ds:KeyInfo>\n'
        f'</ds:Signature>'
    )

    return json.dumps({
        'xml':             xml,
        'signature_id':    sig_id,
        'reference_id':    ref_id,
        'algorithm':       _SIG_ALGO,
        'digest_method':   _DIGEST_ALGO,
        'c14n_method':     _C14N_ALGO,
        'digest_value':    digest_value,
        'signature_value': signature_value,
    }, ensure_ascii=False)


# ── Generator class ────────────────────────────────────────────────────────────

class UblGenerator:
    """UBL 2.1 E-Invoice and W3C XMLDSig generator."""

    def generate(self, data_type: str, **kwargs) -> str:
        if data_type == 'ubl_invoice':
            return generate_ubl_invoice()
        if data_type == 'xmldsig':
            return generate_xmldsig()
        raise UnknownDataTypeError(f"Unknown type '{data_type}'")
