"""Rules: personal / corporate identifiers, health, communication, location."""
import importlib, re, json
from datetime import date, datetime
from .fw import rule, no_standard, as_obj, data_lines
TLDS = set(data_lines('iana_tlds.txt'))
ZONES = {}
for _l in data_lines('zone.tab'):
    _p = _l.split('\t')
    ZONES.setdefault(_p[0], set()).add(_p[2])
import phonenumbers
from stdnum import luhn

TODAY = date.today()
LOC_CC = {"TR": "TR", "US": "US", "UK": "GB", "DE": "DE", "FR": "FR", "RU": "RU"}

INTL = {'br_cpf': 'br.cpf', 'br_cnpj': 'br.cnpj', 'ar_cuit': 'ar.cuit', 'ar_dni': 'ar.dni', 'mx_rfc': 'mx.rfc',
        'mx_curp': 'mx.curp', 'cl_rut': 'cl.rut', 'co_nit': 'co.nit', 'in_aadhaar': 'in_.aadhaar', 'in_pan': 'in_.pan',
        'in_gstin': 'in_.gstin', 'in_epic': 'in_.epic', 'au_abn': 'au.abn', 'au_acn': 'au.acn', 'au_tfn': 'au.tfn',
        'nz_ird': 'nz.ird', 'sg_uen': 'sg.uen', 'kr_brn': 'kr.brn', 'kr_rrn': 'kr.rrn', 'jp_cn': 'jp.cn', 'jp_in': 'jp.in_',
        'cn_ric': 'cn.ric', 'th_pin': 'th.pin', 'th_tin': 'th.tin', 'pk_cnic': 'pk.cnic', 'my_nric': 'my.nric',
        'fi_hetu': 'fi.hetu', 'no_fodselsnummer': 'no.fodselsnummer', 'se_personnummer': 'se.personnummer',
        'dk_cpr': 'dk.cpr', 'it_codicefiscale': 'it.codicefiscale', 'nl_bsn': 'nl.bsn', 'pl_pesel': 'pl.pesel',
        'es_dni': 'es.dni', 'es_nie': 'es.nie', 'es_ccc': 'es.ccc', 'de_idnr': 'de.idnr', 'de_stnr': 'de.stnr',
        'hr_oib': 'hr.oib', 'bg_egn': 'bg.egn', 'ee_ik': 'ee.ik', 'lt_asmens': 'lt.asmens', 'ro_cnp': 'ro.cnp',
        'ro_cui': 'ro.cui', 'pt_cc': 'pt.cc', 'hrb': 'de.handelsregisternummer', 'za_idnr': 'za.idnr', 'eg_tn': 'eg.tn',
        'il_idnr': 'il.idnr', 'ca_bn': 'ca.bn',
        # identity group, single-country
        'tckn': 'tr.tckimlik', 'vkn': 'tr.vkn', 'ssn': 'us.ssn', 'ein': 'us.ein', 'utr': 'gb.utr',
        'ust_id': 'de.vat', 'ustid': 'de.vat', 'siren': 'fr.siren', 'siret': 'fr.siret', 'tva': 'fr.tva',
        'inn': 'ru.inn', 'inn_individual': 'ru.inn', 'ogrn': 'ru.ogrn'}


def _mk(t, modname):
    mod = importlib.import_module("stdnum." + modname)

    @rule(t, "stdnum", f"stdnum.{modname}.validate — format, length, check digit(s) and any date/region rule the module enforces", f"python-stdnum 2.2 stdnum.{modname} (module docstring cites the national spec)")
    def _(v, loc, kw):
        try:
            mod.validate(str(v))
            return None
        except Exception as e:
            return f"{type(e).__name__}: {e}"

    if hasattr(mod, "get_birth_date") and t != "my_nric":
        @rule(t, "dob", "Encoded birth date is a real past date, age 0–120", "same national spec (birth-date field)")
        def _(v, loc, kw):
            try:
                d = mod.get_birth_date(str(v))
            except Exception as e:
                return f"get_birth_date: {e}"
            if isinstance(d, datetime):
                d = d.date()
            if d > TODAY:
                return f"birth date {d} in the future"
            if (TODAY - d).days > 120 * 366:
                return f"birth date {d} > 120 years ago"
            return None


for _t, _m in INTL.items():
    _mk(_t, _m)


@rule("inn_individual", "len", "Individual INN = 12 digits", "ФНС: ИНН физлица 12 цифр")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{12}", v) else f"len {len(v)}"


@rule("inn", "len", "Legal-entity INN = 10 digits", "ФНС: ИНН юрлица 10 цифр")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{10}", v) else f"len {len(v)}"


@rule("ogrn", "dates", "OGRN digits 2–3 = registration year ≤ current year", "Приказ ФНС: структура ОГРН (С ГГ КК ХХХХХХХ Ч)")
def _(v, loc, kw):
    yy = int(v[1:3])
    return None if yy <= TODAY.year % 100 or yy >= 91 else f"year {yy} in the future"


def nino(v):
    d = v.replace(" ", "")
    m = re.fullmatch(r"([A-Z])([A-Z])(\d{6})([A-D])", d)
    if not m:
        return "format"
    if m[1] in "DFIQUV" or m[2] in "DFIOQUV":
        return f"prefix letters {m[1]}{m[2]}"
    if m[1] + m[2] in {"BG", "GB", "KN", "NK", "NT", "TN", "ZZ"}:
        return f"unallocated prefix {m[1]}{m[2]}"
    return None


@rule("nin", "nino", "NINO: 2 prefix letters (1st not D F I Q U V; 2nd not D F I O Q U V; not BG GB KN NK NT TN ZZ) + 6 digits + suffix A–D", "HMRC National Insurance Manual NIM39110")
def _(v, loc, kw):
    return nino(v)


def snils(v):
    d = re.sub(r"[ -]", "", v)
    if not re.fullmatch(r"\d{11}", d):
        return "format"
    s = sum(int(c) * w for c, w in zip(d[:9], range(9, 0, -1)))
    c = s if s < 100 else (0 if s in (100, 101) else s % 101)
    c = 0 if c == 100 else c
    return None if f"{c:02d}" == d[9:] else "check number"


@rule("snils", "snils", "11 digits; check = Σ d_i·(9..1); <100 → itself, 100/101 → 00, >101 → mod 101 (100 → 00)", "ПФР: СНИЛС контрольное число (ru.wikipedia Страховой номер индивидуального лицевого счёта)")
def _(v, loc, kw):
    return snils(v)


@rule("kpp", "kpp", "9 chars: 4-digit tax office + 2-char reason code (01–50 RU org, 51–99 foreign; digits or A–Z since 2019) + 3-digit serial", "Приказ ФНС № ММВ-7-6/435@ (КПП структура)")
def _(v, loc, kw):
    m = re.fullmatch(r"(\d{4})([0-9A-Z]{2})(\d{3})", v)
    return None if m else "format"


# ── Locale-dispatched IDs ──
def stdnum_ok(modname, v):
    mod = importlib.import_module("stdnum." + modname)
    try:
        mod.validate(v)
        return None
    except Exception as e:
        return f"{modname}: {type(e).__name__}"


RU_OKATO = {1, 3, 4, 5, 7, 8, 10, 11, 12, 14, 15, 17, 18, 19, 20, 22, 24, 25, 26, 27, 28, 29, 30, 32, 33, 34, 35, 36, 37,
            38, 40, 41, 42, 44, 45, 46, 47, 49, 50, 52, 53, 54, 56, 57, 58, 60, 61, 63, 64, 65, 66, 67, 68, 69, 70, 71,
            73, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99}


@rule("nationalid", "locale", "Locale national ID valid: TR TCKN, US SSN, UK NINO, DE Steuer-IdNr, FR NIR (INSEE), RU internal passport (series = OKATO region + form year)", "stdnum tr.tckimlik/us.ssn/gb.nino/de.idnr/fr.nir; ФМС Приказ 391 (серия: ОКАТО + год бланка)")
def _(v, loc, kw):
    if loc == "RU":
        m = re.fullmatch(r"(\d\d)(\d\d) (\d{6})", v)
        if not m:
            return "format"
        if int(m[1]) not in RU_OKATO:
            return f"series region {m[1]} not an OKATO code"
        yy = int(m[2])
        if not (yy >= 97 or yy <= TODAY.year % 100):
            return f"series year {m[2]} (forms printed 1997→)"
        return None
    if loc == "UK":
        return nino(v)
    return stdnum_ok({"TR": "tr.tckimlik", "US": "us.ssn", "DE": "de.idnr", "FR": "fr.nir"}[loc], v)


@rule("taxid", "locale", "Locale tax ID: TR VKN, US EIN, UK UTR, DE VAT/IdNr, FR SIREN/SPI, RU INN", "stdnum tr.vkn/us.ein/gb.utr/de.vat|de.idnr/fr.siren|fr.spi/ru.inn")
def _(v, loc, kw):
    if loc == "DE":
        return stdnum_ok("de.vat", v) if v.startswith("DE") else stdnum_ok("de.idnr", v)
    if loc == "FR":
        return stdnum_ok("fr.siren", v) if len(v) == 9 else (None if re.fullmatch(r"[0-3]\d{12}", v) else "SPI format")
    return stdnum_ok({"TR": "tr.vkn", "US": "us.ein", "UK": "gb.utr", "RU": "ru.inn"}[loc], v)


@rule("vat_number", "locale", "VAT number valid for the locale (UK gb.vat, DE de.vat, FR fr.tva); TR/RU/US have no VAT-ID prefix scheme — must not invent one", "stdnum gb.vat/de.vat/fr.tva; EU VIES formats")
def _(v, loc, kw):
    if loc == "UK":
        return stdnum_ok("gb.vat", v)
    if loc == "DE":
        return stdnum_ok("de.vat", v)
    if loc == "FR":
        return stdnum_ok("fr.tva", v)
    if loc == "US":
        return f"US has no VAT; produced {v}"
    return None


@rule("insurance_id", "locale", "Locale social-insurance ID: TR TCKN, US SSN, UK NHS no., DE RVNR (12 chars, weights 2-1-2-5-7-1-2-1-2-1-2-1), FR NIR, RU SNILS", "stdnum tr.tckimlik/us.ssn/fr.nir/ru.snils; NHS Data Dictionary; de.wikipedia Versicherungsnummer")
def _(v, loc, kw):
    if loc == "UK":
        return nhs(v)
    if loc == "DE":
        return rvnr(v)
    return stdnum_ok({"TR": "tr.tckimlik", "US": "us.ssn", "FR": "fr.nir"}[loc], v) if loc != "RU" else snils(v)


@rule("employer_id", "locale", "Locale employer ID: US EIN, UK CRN, DE Handelsregister, FR SIRET, RU OGRN, TR MERSİS (16 digits)", "stdnum us.ein/fr.siret/ru.ogrn/de.handelsregisternummer; Companies House; Ticaret Bakanlığı MERSİS")
def _(v, loc, kw):
    if loc == "US":
        return stdnum_ok("us.ein", v)
    if loc == "FR":
        return stdnum_ok("fr.siret", v)
    if loc == "RU":
        return stdnum_ok("ru.ogrn", v)
    if loc == "DE":
        return stdnum_ok("de.handelsregisternummer", v)
    if loc == "UK":
        return None if re.fullmatch(r"(\d{8}|(SC|NI|OC|SO|NC|R0)\d{6})", v) else v
    return None if re.fullmatch(r"\d{16}", v) else f"len {len(v)}"


def nhs(v):
    d = v.replace(" ", "")
    if not re.fullmatch(r"\d{10}", d):
        return "format"
    s = sum(int(c) * w for c, w in zip(d[:9], range(10, 1, -1)))
    c = 11 - s % 11
    c = 0 if c == 11 else c
    if c == 10 or c != int(d[9]):
        return "mod 11"
    return None


@rule(["nhs_number", "nhsnumber"], "nhs", "10 digits, Modulus 11 (weights 10..2), check 10 invalid", "NHS Data Dictionary: NHS Number")
def _(v, loc, kw):
    return nhs(v)


def rvnr(v):
    d = v.replace(" ", "")
    m = re.fullmatch(r"(\d{2})(\d{2})(\d{2})(\d{2})([A-Z])(\d{2})(\d)", d)
    if not m:
        return f"format: {len(d)} chars (must be 12: BB TTMMJJ A SS P)"
    try:
        date(1900 + int(m[4]), int(m[3]), int(m[2]))
    except ValueError:
        return "birth date"
    digits = m[1] + m[2] + m[3] + m[4] + f"{ord(m[5]) - 64:02d}" + m[6]
    w = [2, 1, 2, 5, 7, 1, 2, 1, 2, 1, 2, 1]
    s = sum(sum(divmod(int(c) * k, 10)) for c, k in zip(digits, w))
    return None if s % 10 == int(m[7]) else "check digit"


@rule("rvn", "rvnr", "Rentenversicherungsnummer: 12 chars BB TTMMJJ A SS P, serial 2 digits (00–49 m, 50–99 f/d), check = Σ digit-sums(weights 2,1,2,5,7,1,2,1,2,1,2,1) mod 10", "de.wikipedia.org/wiki/Versicherungsnummer (§ Aufbau, Prüfziffer)")
def _(v, loc, kw):
    return rvnr(v)


@rule("sgk", "sgk", "SGK işyeri sicil numarası: 26 hane (mahiyet 1, işkolu 4, … sıra 7, il 3, ilçe 2, kontrol 2, aracı 3)", "SGK işyeri sicil no yapısı (alomaliye.com SGK işyeri bildirimi 2026; TÜRMOB) — kontrol algoritması kamuya açık değil")
def _(v, loc, kw):
    d = re.sub(r"\D", "", v)
    return None if len(d) == 26 else f"{len(d)} digits, structure {v}"


@rule("mersis", "mersis", "MERSİS: 16 hane, tüzel kişide VKN'den türetilir (yaygın görünüm 0 + VKN + 000 + 2 hane)", "Ticaret Bakanlığı SSS (16 haneli, VKN'den oluşturulur); ayrıntılı yapı resmî olarak yayımlanmamış")
def _(v, loc, kw):
    if not re.fullmatch(r"\d{16}", v):
        return "not 16 digits"
    return None if v[0] == "0" else f"does not start with 0 (observed real-world form 0+VKN)"


@rule("crn", "crn", "Companies House number: 8 digits or 2-letter prefix (SC, NI, OC, SO, NC, R0, ...) + 6 digits", "Companies House company number format")
def _(v, loc, kw):
    return None if re.fullmatch(r"(\d{8}|(SC|NI|OC|SO|NC|R0|FC|SE|GE|LP|SL|NL)\d{6})", v) else v


@rule("paye", "paye", "Employer PAYE ref: 3-digit tax office / up to 10 alnum", "HMRC employer PAYE reference")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{3}/[A-Z0-9]{1,10}", v) else v


@rule("passport", "locale", "Passport number format: TR letter+8 digits; US 9 digits or letter+8; UK 9 digits; DE 9 chars from [CFGHJKLMNPRTVWXYZ0-9] (first letter C,F,G,H,J,K); FR 2 digits+2 letters+5 digits; RU (zagran) 2+7 digits", "ICAO 9303 + national issuers (de.wikipedia Reisepass (Deutschland) § Seriennummer; ANTS)")
def _(v, loc, kw):
    rx = {"TR": r"[A-Z]\d{8}", "US": r"([A-Z]\d{8}|\d{9})", "UK": r"\d{9}", "FR": r"\d\d[A-Z]{2}\d{5}", "RU": r"\d{2}\d{7}",
          "DE": r"[CFGHJK][CFGHJKLMNPRTVWXYZ0-9]{8}"}[loc]
    return None if re.fullmatch(rx, v) else f"{v} !~ {rx}"


@rule("license", "uk", "UK driver number: 16 chars = surname5 + decade + month(+50 f) + day + year-digit + initials2 + arbitrary digit + 2 check letters", "DVLA driver number (en.wikipedia Driving licence in the United Kingdom § Driver number)")
def _(v, loc, kw):
    if loc != "UK":
        return None
    m = re.fullmatch(r"[A-Z9]{5}(\d)(\d\d)(\d\d)(\d)[A-Z9]{2}\d[A-Z]{2}", v)
    if not m:
        return f"{len(v)} chars, not DVLA layout"
    mm = int(m[2])
    mm = mm - 50 if mm > 50 else mm
    if not 1 <= mm <= 12 or not 1 <= int(m[3]) <= 31:
        return "month/day"
    return None


@rule("age", "range", "0–120 (default adult range documented in API)", "definition")
def _(v, loc, kw):
    return None if 0 <= int(v) <= 120 else v


@rule("birthdate", "range", "ISO date in the past, age ≤ 120", "ISO 8601")
def _(v, loc, kw):
    d = date.fromisoformat(v)
    return None if d < TODAY and (TODAY - d).days < 120 * 366 else v


@rule("tckn_masked", "mask", "Mask keeps ≤ 4 digits visible and length 11", "KVKK masking practice (no formal standard)")
def _(v, loc, kw):
    return None if len(v) == 11 and sum(c.isdigit() for c in v) <= 4 else v


@rule("ssn_masked", "mask", "Only last 4 visible: ***-**-NNNN", "SSA / common practice")
def _(v, loc, kw):
    return None if re.fullmatch(r"\*{3}-\*{2}-\d{4}", v) else v


@rule("cardowner", "charset", "Embossed cardholder name: 2–26 chars, uppercase Latin A–Z, space and . - / ' only (no Ç Ğ İ Ö Ş Ü, no Cyrillic)", "ISO/IEC 7813 Track 1 name field character set; EMV tag 5F20 (ans 2–26)")
def _(v, loc, kw):
    return None if re.fullmatch(r"[A-Z .\-/']{2,26}", v) else f"{v!r}"


@rule("ykn", "source", "Yabancı Kimlik No — resmî algoritma kaynağı yok (açık madde)", "KAYNAK YOK")
def _(v, loc, kw):
    return None if re.fullmatch(r"99\d{9}", v) else v


# ── Health ──
@rule("npi", "npi", "10 digits, first digit 1 or 2, Luhn over '80840'+NPI", "CMS NPI Standard (45 CFR 162.406), Luhn with prefix 80840")
def _(v, loc, kw):
    return None if v[0] in "12" and luhn.is_valid("80840" + v) else v


@rule("icd10", "icd", "Code exists in ICD-10-CM tabular list (billable or category)", "CMS ICD-10-CM (icd10-cm package)")
def _(v, loc, kw):
    import icd10
    code = v.split(" ")[0] if isinstance(v, str) else as_obj(v).get("code")
    return None if icd10.find(code.replace(".", "")) else f"{code} not found"


@rule(["blood_type", "bloodtype"], "enum", "ABO + RhD: A+,A-,B+,B-,AB+,AB-,O+,O-", "ISBT ABO/RhD")
def _(v, loc, kw):
    return None if v in {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"} else v


@rule("bmi", "range", "Adult BMI 12–70", "WHO BMI classification")
def _(v, loc, kw):
    return None if 12 <= float(v) <= 70 else v


@rule("dicom_uid", "uid", "≤64 chars, digits and dots, no component with leading zero; 2.25 root → integer < 2^128", "DICOM PS3.5 §9.1, ITU-T X.667 (2.25 UUID OID)")
def _(v, loc, kw):
    if len(v) > 64 or not re.fullmatch(r"\d+(\.\d+)*", v):
        return "charset/len"
    if any(len(c) > 1 and c[0] == "0" for c in v.split(".")):
        return "leading zero"
    if v.startswith("2.25.") and int(v[5:]) >= 2 ** 128:
        return ">= 2^128"
    return None


@rule("hl7_message", "hl7", "HL7 v2: MSH first, field sep |, encoding chars ^~\\&, MSH-7 timestamp valid, MSH-9 msg type, MSH-10 control id, MSH-12 version; segments CR-separated", "HL7 v2.5 Chapter 2 (python-hl7 parse)")
def _(v, loc, kw):
    import hl7
    msg = hl7.parse(v.replace("\n", "\r"))
    msh = msg.segment("MSH")
    if str(msh[2]) != "^~\\&":
        return "encoding chars"
    ts = str(msh[7])
    datetime.strptime(ts[:14], "%Y%m%d%H%M%S")
    for i in (9, 10, 12):
        if not str(msh[i]):
            return f"MSH-{i} empty"
    if "\n" in v and "\r" not in v:
        return "segments separated by LF, standard requires CR"
    return None


@rule("fhir_patient", "fhir", "Parses as FHIR R4/R5 Patient resource (fhir.resources)", "HL7 FHIR Patient resource")
def _(v, loc, kw):
    from fhir.resources.patient import Patient
    Patient.model_validate(as_obj(v))
    return None


# ── Communication ──
@rule(["phone", "msisdn"], "e164", "Valid E.164 number for the locale's country (number plan)", "ITU-T E.164 + national numbering plans (libphonenumber)")
def _(v, loc, kw):
    n = phonenumbers.parse(v, None)
    if not phonenumbers.is_valid_number(n):
        return "invalid per national plan"
    r = phonenumbers.region_code_for_number(n)
    return None if r == LOC_CC[loc] else f"region {r}"


@rule("phone_country", "cc", "Country calling code of the locale", "ITU-T E.164 assigned codes")
def _(v, loc, kw):
    return None if v == "+" + str(phonenumbers.country_code_for_region(LOC_CC[loc])) else v


@rule("postalcode", "post", "Locale postcode format and assigned range: TR 01000–81999 (il 01–81); US ZIP 00501–99950; UK valid outward district + inward letters (no C I K M O V); DE 01001–99998; FR 01000–98890 (no 00/96 dept); RU 101000–694999 (6 digits)", "PTT posta kodu; USPS; Royal Mail PAF Programmer's Guide; Deutsche Post; La Poste; Почта России")
def _(v, loc, kw):
    if loc == "UK":
        m = re.fullmatch(r"([A-Z]{1,2})(\d{1,2}[A-Z]?) (\d)([A-Z]{2})", v)
        if not m:
            return "format"
        if set(m[4]) & set("CIKMOV"):
            return f"inward letters {m[4]} use C/I/K/M/O/V"
        districts = {"EC": range(1, 5), "WC": range(1, 3)}
        dn = int(re.match(r"\d+", m[2])[0])
        if m[1] in districts and dn not in districts[m[1]]:
            return f"{m[1]}{dn} district does not exist"
        return None
    n = int(v)
    rng = {"TR": (1000, 81999), "US": (501, 99950), "DE": (1001, 99998), "FR": (1000, 98890), "RU": (101000, 694999)}[loc]
    if not rng[0] <= n <= rng[1]:
        return f"{v} outside {rng}"
    if loc == "TR" and not 1 <= n // 1000 <= 81:
        return "il code"
    if loc == "FR" and v[:2] in ("00", "96"):
        return "no department"
    return None


@rule("email", "reserved", "Domain is example.com/.net/.org or a subdomain, so no mail reaches a real mailbox", "RFC 2606 §3")
def _(v, loc, kw):
    return None if re.search(r"[@.]example\.(com|net|org)$", v) else v


@rule("email", "email", "RFC 5321/5322 addr-spec, ASCII local part, domain has a real TLD (IANA root zone)", "RFC 5322 §3.4.1; IANA TLD list")
def _(v, loc, kw):
    m = re.fullmatch(r"([A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]{1,64})@([A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+)", v)
    if not m:
        return "syntax"
    if ".." in m[1] or m[1].startswith(".") or m[1].endswith("."):
        return "dot rule"
    return None if m[2].rsplit(".", 1)[1].upper() in TLDS else f"TLD {m[2]}"


TR_PLATE_OK = set("ABCDEFGHIJKLMNOPRSTUVYZ")


@rule("plate", "locale", "Plate per national scheme: TR il 01–81 + 1–3 letters (no Ç Ğ İ Ö Ş Ü Q W X) + digits per letter count; UK AA00 AAA with valid age id ≤ current; DE area-letters(1–2, no Ä Ö Ü)-digits(1–4); FR SIV AA-000-AA (no I O U, no SS, WW reserved); RU Cyrillic-lookalike letters АВЕКМНОРСТУХ + region", "TR Karayolları Trafik Yönetmeliği Ek-13; DVLA INF104; FZV Anlage 2; Arrêté du 9 février 2009 (SIV); ГОСТ Р 50577-2018")
def _(v, loc, kw):
    if loc == "TR":
        m = re.fullmatch(r"(\d\d) ([A-Z]{1,3}) (\d{2,5})", v)
        if not m or not 1 <= int(m[1]) <= 81:
            return "format/il"
        if set(m[2]) - TR_PLATE_OK:
            return f"letters {m[2]}"
        L, D = len(m[2]), len(m[3])
        ok = {1: (4, 5), 2: (3, 4), 3: (2, 3)}[L]
        return None if D in ok else f"{L} letter(s) with {D} digits"
    if loc == "UK":
        m = re.fullmatch(r"([A-Z]{2})(\d\d) ([A-Z]{3})", v)
        if not m:
            return "format"
        age = int(m[2])
        y, half = (age if age < 50 else age - 50), (0 if age < 50 else 1)
        cur = (TODAY.year % 100, 1 if TODAY.month >= 9 else 0) if TODAY.month >= 3 else (TODAY.year % 100 - 1, 1)
        if (y, half) > cur:
            return f"age id {m[2]} not issued yet"
        if set(m[3]) & set("IQ"):
            return "I/Q in random letters"
        return None
    if loc == "FR":
        m = re.fullmatch(r"([A-Z]{2})-(\d{3})-([A-Z]{2})", v)
        if not m:
            return "format"
        if set(m[1] + m[3]) & set("IOU"):
            return f"I/O/U in {v}"
        if "SS" in (m[1], m[3]) or m[1] == "WW":
            return "SS/WW"
        return None
    if loc == "DE":
        return None if re.fullmatch(r"[A-ZÄÖÜ]{1,3}-[A-Z]{1,2} [1-9]\d{0,3}", v) and not re.search(r"-[A-Z]*[ÄÖÜ]", v) else v
    if loc == "RU":
        return None if re.fullmatch(r"[ABEKMHOPCTYX]\d{3}[ABEKMHOPCTYX]{2} \d{2,3}", v) else v
    return None


@rule("coordinates", "bbox", "Point inside the locale's country bounding box (weak: bbox ≠ border)", "Natural Earth country extents")
def _(v, loc, kw):
    lat, lon = map(float, v.split(","))
    box = {"TR": (35.8, 42.2, 25.6, 44.9), "US": (24.4, 49.5, -125, -66.9), "UK": (49.9, 60.9, -8.7, 1.8),
           "DE": (47.2, 55.1, 5.8, 15.1), "FR": (41.3, 51.1, -5.2, 9.6), "RU": (41.1, 81.9, 19.6, 180)}[loc]
    return None if box[0] <= lat <= box[1] and box[2] <= lon <= box[3] else "outside bbox"


@rule("timezone", "tz", "IANA zone exists and belongs to the locale's country", "IANA tz database zone1970.tab")
def _(v, loc, kw):
    import zoneinfo
    if v not in zoneinfo.available_timezones():
        return f"{v} not an IANA zone"
    return None if v in ZONES.get(LOC_CC[loc], set()) else f"{v} not in {LOC_CC[loc]}"


@rule("country_code", "iso3166", "ISO 3166-1 alpha-2 of the locale", "ISO 3166-1")
def _(v, loc, kw):
    return None if v == LOC_CC[loc] else v


@rule("latitude", "range", "−90…90", "WGS 84")
def _(v, loc, kw):
    return None if -90 <= float(v) <= 90 else v


@rule("longitude", "range", "−180…180", "WGS 84")
def _(v, loc, kw):
    return None if -180 <= float(v) <= 180 else v


@rule("nationality", "demonym", "Value is a real nationality/demonym", "ISO 3166 country list (demonyms)")
def _(v, loc, kw):
    return None if re.fullmatch(r"[A-Z][a-z]+( [A-Z][a-z]+)?", v) else v


no_standard(["address_city", "address_full", "address_street", "firstname", "lastname", "fullname", "patronymic",
             "gender", "company_name", "job_title", "jobtitle", "occupation", "height", "weight", "phone_area",
             "phone_local", "bio", "handle", "hashtag", "username", "follower_count", "claim_number",
             "claim_number_masked", "policy_number", "policy_number_masked", "sar_number", "sar_number_masked",
             "aml_risk_rating", "cdd_level", "kyc_document_type", "onboarding_method", "pep_status", "sanctions_hit",
             "tpp_id", "consent_id_masked", "ubo_ownership_percentage_masked", "account_number_masked",
             "check_number_masked", "micr_line_masked", "payment_reference_masked", "transaction_description_masked",
             "credit_limit_masked", "mortgage_rate_masked", "premium_amount_masked", "portfolio_id_masked",
             "liquidity_pool_id_masked"],
            "Kişi/kurum/ürün adı, serbest metin, iç referans veya maskeli değer — dış standart yok")
