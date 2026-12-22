# Changelog

All notable changes to Mock Jutsu are documented here.

## [1.2.0] - 2026-12-22

A full audit (all 390 types × 6 locales, external validators, published specs)
found invalid output in a few types and — more often — silent fallbacks on
unknown parameter values. Every fix below has a spec-oracle test whose expected
values come from the standard, not from Mock Jutsu's own tables.

### Breaking
- **Invalid input raises instead of falling back.** Unknown type, unsupported locale,
  unknown/misspelled parameter or invalid value → `MockJutsuError` (subclass of `ValueError`).
  Previously e.g. `network='mastercard'` produced Visa numbers, `currency='ltc'` Bitcoin
  addresses, `locale='ZZ'` Turkish data, `words=13` a 12-word mnemonic, `format='xml'` JSON.
- No more `"ERROR: ..."` strings as data. REST API returns `404`/`422` instead of HTTP 200.
- CLI exits with code 1 on invalid input; `--merchant` and `--city` removed (never used).
- `cardnetwork` returns `MASTERCARD` instead of `MC`; adds `DINERS` and `RUPAY`.

- **One REST API.** The Docker image now serves the same application as `mockjutsu start-api`. Docker users:
  `/profile`, `/company` and `/template` answer in `result` (was `results`), `/health` says `ok`, `/list` is a flat
  list, invalid bodies return 422 instead of HTTP 200, `/export` takes `schema` or `types` (was `schema_map`).
- REST limits: 1,000 records, 100 fields, 100 profiles/companies, `dims`/`nnz` 4,096, `pattern` 200 characters.
- `reverse_regex` raises for a pattern it cannot fully match; it used to return a non-matching string.
- E-mail and host names use only domains reserved by RFC 2606; seven of the old ones were real domains.
- `ubl_invoice`: GİB invoice number (`ABC2026000000001`), no more `IHTIYAT` type, VAT 1/10/20 %, new fields
  `profile_id`, `withholding_amount`, `payable_amount`.
- `policy_number` and `claim_number` have an 8-digit sequence; `mockjutsu generate` without a type exits with 2.

### Added
- `from mockjutsu import jutsu`, `mockjutsu --version`, type marker `py.typed`.
- `reverse_regex`: backreferences, conditionals, lookarounds (Python and CLI; the REST API answers 422 for them,
  because matching a hostile pattern could block the server).
- `export(excel_safe=True)` / `--excel-safe` for CSV files opened in a spreadsheet.

### Fixed
- `cardnum`: IIN ranges per ISO/IEC 7812 registry — JCB 3528–3589 (≈40% of JCB numbers
  were outside it), Mastercard 2221–2720 added, Discover 644–649, Mir 2200–2204, full Maestro
  list; Diners Club and RuPay added; aliases (`mastercard`, `american express`, `union pay`…).
- `npi`: first digit 1 or 2 per CMS (≈80% were invalid).
- `figi`: no `BM`/`BS` prefixes (OMG FIGI 1.0 forbids BS, BM, GG, GB, GH, KY, VG; ≈20% invalid).
- `isbn13`: 979 prefix uses its own registration groups; never 979-0 (that is ISMN).
- `tracking_number` (USPS): check digit per USPS Publication 199 §4.6 (was Luhn); `carrier=dhl` honoured.
- `emv_qr_p2p/pos/atm`: merchant name/city transliterated to ASCII and length-capped (EMVCo "ans").
- `profile` e-mail: dotless `ı` and Cyrillic transliterated (shared `to_ascii`, ICAO 9303).
- `export(format='csv')`: RFC 4180 quoting; `format='sql'` validates table/column identifiers.
- `age`: `min == max` returns exactly that value; `min > max` raises.
- `forex_rate`: accepts `EURUSD`, derives inverse pairs; unsupported pairs raise (were random 0.5–150).

### Fixed — outside-in audit (2026-12-22, second part)
- `profile`: French NIR carries the profile's sex and birth date; Russian passports are not printed before age 14.
- `company`: SIRET starts with the SIREN, MERSİS contains the VKN, INN and OGRN name one region, BIC and IBAN
  belong to one bank (TR, DE, FR, UK; Russian bank codes are not cross-checked).
- `ubl_invoice` passes the UBL-TR 1.2.1 XSD and the GİB schematron for sales, return, withholding and exempt invoices.
- `mask=True` hides private key, WIF and keypair of wallets, and policy/claim numbers.
- `export`: nested values as JSON, SQL `TRUE`/`FALSE`/`NULL`, `3ds_*` columns quoted.
- `x509_cert`: ECDSA no longer with 2048/4096-bit keys; CA names are fictional.
- `username`, `email`, `policy_number`, `claim_number`: fewer than 0.5 % repeats in 20,000 values (username was 41 %).
- `public_ip`, `ipv4`: never from the carrier-grade NAT range 100.64.0.0/10.

### Fixed — second audit (2026-12-11, rule-by-rule against each standard)
Payments / banking:
- `sepa_qr`: free-text reference moved out of the structured (ISO 11649 RF) line; RF references generated (EPC069-12).
- `nacha_ach`: batch/file control debit total was set equal to the credit total although the file has no debits.
- `pain001`, `sepa_mandate`, `transaction`, `camt053`, `mt940`, `iban`: one canonical IBAN generator — SWIFT
  registry BBAN structure plus national check digits (FR clé RIB, BE, ES, IT CIN). GB/NL/IT BBANs had the wrong
  layout; FR RIB keys were ~99 % wrong; `transaction[RU]` used Turkish IBANs.
- `camt053`: valid against the **official** ISO 20022 XSD — `<Sts>BOOK</Sts>`, balances before entries,
  US accounts in `<Othr><Id>` instead of `<IBAN>`.
- `sepa_mandate`: creditor identifier check digits exclude the business code (EPC262-08; vector DE98ZZZ09999999999).
- `fedwire`: party tags in FAIM `ID code + *` layout; CTR adds `{5000}` originator.
- `iso8583_reversal`: original data in DE90 (n42, ISO 8583:1987) with secondary bitmap — DE56 is 1993-only.
- `emv_qr_p2p/atm/pos`: mandatory MCC (52), city (60) and template 26 GUI (sub-ID 00) added.
- `isin` / `nsin`: NSIN follows the national scheme (US CUSIP, GB 00+SEDOL, DE 000+WKN, FR 000+SICOVAM).
- `expiry`: never in the past. `settlement_date`: US T+1, others T+2. `option_contract`: expiry on a Friday.
- `mic` / `ric`: only codes that exist (XETK, .ISTE, .LN, .XETR removed).
Cards / identity:
- `pin_block_fmt3`: fill nibbles random A–F (ISO 9564-1); were 0–9.
- `rvn`, `insurance_id[DE]`: 12 characters with weights 2,1,2,5,7,1,2,1,2,1,2,1 (was 13 chars, wrong weights).
- `cardowner`: embossable charset only (A–Z, space . - / '), transliterated, ≤ 26 chars.
- `license[UK]`: DVLA 16-char layout. `passport[DE]`: PassV charset. `postalcode[UK/RU/FR]`: existing districts/ranges.
- `phone`: allocated mobile ranges and correct subscriber length (no NPA 555, DE 0151 has 8 digits, FR 070–072 removed).
- `mx_curp`, `ee_ik`, `lt_asmens`, `ro_cnp`, `no_fodselsnummer`, `bg_egn`, `dk_cpr`: century encoded correctly (no 1800s / future birth dates).
- `nationalid[RU]`: passport series = OKATO region + form year. `plate[TR/FR/UK]`: national letter/digit rules.
Other:
- `isbn13`, `isbn10`: registrant from ranges ISBN International actually assigned.
- `imei`: only real GSMA reporting-body identifiers. `ean8[US]`: no RCN-8 prefixes.
- `edifact_orders`: UNB date YYMMDD for syntax version 3. `vehicle`: VIN WMI matches the make, year code matches the year.
- `mqtt_payload`: °F derived from °C. `ohlcv_candles`: 25 % was used as *daily* volatility (now annual/√252).
- `password_hash`: bcrypt salt/hash padding bits valid. `x509_cert`: CA/B Forum validity limits (SC-081).
- `useragent`, `ipv6`, `block_hash`, `nfc_tag`, `rfid_uid`, `pcap_hex` (IP/TCP checksums), `signature`, `color`.

### Fixed — outside-in audit (2026-12-22)
Masking (**values that used to stay readable are now masked**):
- `camt053`, `mt940`, `pain001`, `sepa_mandate`, `sepa_qr`, `transaction`: every IBAN and ACC account number inside the document.
- `fhir_patient`: list-valued `given` names and `birthDate`; `mrz_*`: every run of 4+ characters; `birthdate` in `14.05.1990` layout.
- **Fails closed:** a value the rule does not recognise is masked generically, a crashing rule returns only `*`,
  an unknown type name raises `UnknownDataTypeError` (all three returned the clear value).
- CLI `template --format csv|sql --mask` ignored `--mask`. CLI `masker` exits with code 1 on invalid input.

Parameters:
- One-sided ranges keep the given side: `balance` (min only / max only), `age`, `date_between`. `NaN` / infinity rejected.
- `pain001`, `sepa_mandate`: debtor account and BIC follow the locale (DE, FR, UK); a BIC's country always matches its IBAN.
- `patronymic`: returned an empty string for every locale but RU; now a Russian patronymic everywhere, like other national types.
- `tracking_number` (UPS): check digit was wrong (letters count as (ASCII−3) mod 10); verified with published tracking numbers.
- REST: `/bulk` of `start-api` ignored every parameter except `count` and `locale` (`network=mastercard` returned Visa).
  Both apps now share one parameter list for `/generate` and `/bulk`, add `description`, `strict`, `prefix`, `mask`,
  and answer 422 to an unknown query parameter.
- CLI `bulk` accepts the same options as `generate`; new `--description` (icd10) and `--strict` (swift_mt103, pain001, sepa_mandate).

Server:
- `mockjutsu start-api` crashed on every install (it imported uvicorn, which is not a dependency). It runs on Granian now,
  listens on 127.0.0.1 by default (`--host` to change) and names the missing extra: `pip install "mockjutsu[server]"`.

Tests:
- `tests/spec/param_cases.py`: every parameter of every type with an expectation written from the request or the standard,
  run against core, CLI, both REST apps and — through `port_check.py --params` — the Java library and the JMeter plugin.
- `port_check.py` failed to fail: types a port could not generate were printed as "unsupported" with exit code 0.
  It now also compares the ports' masking with this package.

### Tests that could not fail — fixed
- New `tests/test_spec_rules.py` + `tests/spec/`: 330+ rules written from the standards (source on every rule)
  run against all 390 types × 6 locales; a new type without rules fails CI.
- `scripts/mutation_check.py`: re-introduces each audited bug; CI fails if a rule does not catch it.
- NINO, SNILS, KPP external tests were **skipped on every run** (python-stdnum has no such modules) while
  counted as validated; replaced with independent checks. Any skip in the validation suites now fails CI.
- Known vectors for `pin_block_fmt3` and `rvn` had been derived from the wrong code; replaced with published ones.
- ISO 20022 XSDs in `compliance/xsd/` were hand-written "simplified" copies; replaced with the official schemas.

### Known open items
- `ykn`: check-digit algorithm (currently Luhn) could not be confirmed from an official source;
  awaiting a real YKN test vector before changing it.
- `mersis`, `sgk`: official internal structure not published — unchanged until a source is found.
- `vat_number[US]`: the US has no VAT; whether to raise or drop the locale is a product decision.

## [1.1.4] - 2026-07-20

### Fixed
- **Docker image REST API was completely non-functional since Docker support was added (2026-06-22, v1.1.0+).** The builder stage installed the bare package plus `granian` only, never `fastapi`/`httpx` — every worker crashed on startup with `ModuleNotFoundError: No module named 'fastapi'` in an infinite respawn loop, and `/health` never came up. Fixed by installing the `[server]` extra (`pip install ".[server]"`), which pulls in `fastapi`, `granian`, and `httpx` together. Verified locally: built the image, ran it, confirmed `/health` responds and `/generate/tckn` returns valid data with all 4 workers stable.

## [1.1.3] - 2026-07-20

### Fixed
- Pin `click!=8.3.*` — click 8.3.0/8.3.1 have a regression in `CliRunner.invoke()` where the `finally` block's `sys.stdout.flush()` runs on an already-closed stream, raising `ValueError: I/O operation on closed file.` This broke essentially every CLI test (1287 failures) for anyone installing during that version window. Fixed upstream in click 8.4; excluding the whole 8.3.x line here since it's the narrowest safe fix without needing an exact good/bad patch boundary.

## [1.1.2] - 2026-07-20

### Added
- `jutsu.masker(type, value)` API — validates then masks a value per PCI DSS / GDPR / KVKK rules, returning `"No Valid Data"` on invalid input
- `cardnum_bin8` type and `--bin8` CLI flag (ISO/IEC 7812:2017 8-digit BIN masking)

### Fixed
- `ubl_invoice`: customer TCKN and supplier VKN now pass real checksum validation (previously random digits with no checksum — always invalid)
- `mt940` / `camt053`: account IBAN now uses real ISO 13616 MOD-97 check digits (previously randomized per its own "checksum approximate" note — invalid almost every time)

### Changed
- Centralized checksum algorithms (Luhn, IBAN MOD-97, ISIN/CUSIP, ABA routing, etc.) into a shared `algorithms` module and added a `validators` module — consolidates several previously duplicated/drifted implementations

## [1.1.1] - 2026-06-24

### Added
- 15 masked variant types (account_number_masked, micr_line_masked, etc.) plus Wave B/C security generators (password, password_hash, cve_id) — 390 total types

### Security
- Upgrade pip in Docker builder stage to fix CVE-2025-8869 and CVE-2026-8643

## [1.1.0] - 2026-06-22

### Added
- Full query parameter support for all API endpoints
- Postman collection with all 390 API endpoints
- Python API widget example in HOW-TO pages
- JMeter plugin section in Installation docs
- Docker Hub installation section in README

### Fixed
- Removed hardcoded locale/network defaults from API

## [1.0.2] - 2026-06-18

### Fixed
- Correct Granian CLI flags (removed uvicorn-specific options)

## [1.0.1] - 2026-06-15

### Fixed
- Performance test: add liquidity_pool_id to HEAVY_TYPES

## [1.0.0] - 2026-06-01

### Initial Release
- 390+ format-valid mock data types across 49 categories
- 6 locales: TR, UK, US, DE, FR, RU
- Real checksums: IBAN, TCKN, Luhn, VIN, NHS, SWIFT, MRZ and more
- CLI tool (`mockjutsu generate`)
- REST API (`mockjutsu start-api`)
- Python package (PyPI: `pip install mockjutsu`)
- JMeter plugin support
- Regulation-aware masking: PCI DSS, GDPR, KVKK, HIPAA
- Zero external dependencies
- 5955 tests passed
