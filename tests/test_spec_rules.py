"""
Spec-rule suite — every data type checked against rules written from the governing standard.

Why this file exists (audit 2026-12-11): earlier "external validator" tests often checked only
one property (a checksum) or nothing at all (three tests were silently skipped for months), and a
few "known vectors" were produced by the generator's own wrong algorithm. Those tests could not
fail. The catalogue in ``tests/spec/`` lists, for each type, every rule of its standard
(length, charset, prefixes/ranges, mandatory fields, internal totals, check digits, locale fit)
together with the document it comes from.

Contract enforced here:
  * every type in ALL_TYPES has at least one rule, or an explicit "no external standard" note;
  * every rule names its source;
  * no rule is broken, except the gaps listed in KNOWN_GAPS (each with a reason) — and a gap
    that no longer fails must be removed from the list (so the list cannot silently go stale);
  * every rule family rejects a known-bad value (the rule is not vacuous).

Requires the ``validation`` extra (stdnum, schwifty, phonenumbers, bip-utils, lxml, …).
"""
import json

import pytest

pytest.importorskip("stdnum", reason="install mockjutsu[validation]")

from mockjutsu.core import ALL_TYPES, jutsu  # noqa: E402
from spec import fw, rules_fin, rules_id, rules_tech, rules_extra  # noqa: E402,F401

LOCALES = ["TR", "US", "UK", "DE", "FR", "RU"]
N = 25

# (type, rule id) → reason. Strict gaps must fail at least once in every run.
KNOWN_GAPS = {
    ("mersis", "mersis"): ("strict", "MERSİS iç yapısı resmî olarak yayımlanmamış; kaynak bulunana kadar değiştirilmedi"),
    ("sgk", "sgk"): ("strict", "SGK 26 haneli sicil yapısının alan uzunlukları tam teyit edilemedi; kaynak bekliyor"),
    ("vat_number", "locale"): ("strict", "ABD'de KDV yok — hata mı fırlatılsın, kaldırılsın mı: ürün kararı bekliyor"),
    ("timestamp_iso", "iso"): ("strict", "ISO 8601 yerel saat (ofsetsiz) — RFC 3339 değil; çıktı biçimi değişikliği ayrı karar"),
    ("credit_score", "range"): ("strict", "Tip tasarım gereği FICO 300–850; DE (SCHUFA) ölçeği desteklenmiyor"),
    ("coordinates", "bbox"): ("loose", "Ülke sınırı değil sınırlayıcı kutu kullanılıyor (gerçekçilik, düşük)"),
}


def _samples(t, loc):
    for kw in fw.VARIANTS.get(t, [{}]):
        for _ in range(N):
            yield kw, jutsu.generate(t, locale=loc, **kw)


def _failures(t, loc):
    out = {}
    for kw, v in _samples(t, loc):
        for rid, _text, _src, fn in fw.RULES.get(t, []):
            try:
                why = fn(v, loc, kw)
            except Exception as e:  # a crashing rule is a failure too
                why = f"rule crashed: {type(e).__name__}: {e}"
            if why:
                sv = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)
                out.setdefault(rid, f"{why} :: {kw or ''} {sv[:160]}")
    return out


def test_every_type_has_rules_or_a_reason():
    missing = sorted(t for t in ALL_TYPES if t not in fw.RULES and t not in fw.CLASS)
    assert not missing, ("New data types need spec rules in tests/spec/ (or an explicit no_standard() "
                         f"reason) before they ship: {missing}")


def test_rules_only_reference_existing_types():
    unknown = sorted(t for t in list(fw.RULES) + list(fw.CLASS) if t not in ALL_TYPES)
    assert not unknown, f"rule catalogue references unknown types: {unknown}"


def test_every_rule_names_its_source():
    bad = [(t, rid) for t, rules in fw.RULES.items() for rid, text, src, _ in rules if not src.strip() or not text.strip()]
    assert not bad, f"rules without a stated source: {bad}"


@pytest.mark.parametrize("loc", LOCALES)
@pytest.mark.parametrize("t", sorted(t for t in ALL_TYPES if t in fw.RULES))
def test_spec_rules(t, loc):
    fails = {rid: why for rid, why in _failures(t, loc).items() if (t, rid) not in KNOWN_GAPS}
    assert not fails, f"{t} [{loc}] breaks its standard:\n" + "\n".join(f"  {k}: {v}" for k, v in fails.items())


@pytest.mark.parametrize("gap", sorted(k for k, (mode, _) in KNOWN_GAPS.items() if mode == "strict"))
def test_known_gaps_are_still_real(gap):
    t, rid = gap
    hit = any(rid in _failures(t, loc) for loc in LOCALES)
    assert hit, f"{gap} no longer fails — it was fixed, remove it from KNOWN_GAPS"


# ── Each rule family must reject a known-bad value (values the generator used to produce) ──
NEGATIVE = [
    ("pin_block_fmt3", "fmt3", "3545333981678946", "TR", {}),                 # 0–9 fill (old bug)
    ("rvn", "rvnr", "65 071119 C 1004", "DE", {}),                            # 13 chars, fabricated vector
    ("sepa_qr", "epc", "BCD\n002\n1\nSCT\nFVNIDE2X\nIstvan Salz\nDE23719830531123766364\nEUR828.50\n\nINV-2026-8076\n\n", "DE", {}),
    ("cardnum", "iin", "4111111111111111", "US", {"network": "mastercard"}),  # Visa for mastercard (original bug)
    ("cardnum", "iin", "3520000000000004", "US", {"network": "jcb"}),         # 3520 outside JCB 3528–3589
    ("npi", "npi", "3123456786", "US", {}),                                   # first digit must be 1/2
    ("isin", "nsin", "US3342224652", "US", {}),                               # NSIN not a CUSIP
    ("cardowner", "charset", "ERGÖNÜL HAYRIOĞLU", "TR", {}),
    ("edifact_orders", "edifact", "UNB+UNOC:3+A:ZZZ+B:ZZZ+20261211:0826+1'\nUNH+X+ORDERS:D:96A:UN'\nUNT+2+X'\nUNZ+1+1'", "TR", {}),
    ("license", "uk", "PMQVP0955655Y236C", "UK", {}),
    ("passport", "locale", "M1SOZOQII", "DE", {}),
    ("postalcode", "post", "WC4 4UR", "UK", {}),
    ("expiry", "fmt", "01/20", "TR", {}),
    ("iso8583_reversal", "de90", "MTI:0400\nBITMAP:7238000008C08100\nDE002:4111111111111111\nDE056:x", "TR", {}),
    ("emv_qr_p2p", "emvmpm", "00020101021126300126TR383892736636931410918001530394954073494.005802TR5913Erkilic Guclu6304AB17", "TR", {}),
    ("mx_curp", "dob", "ULPE700903MCLGMTK1", "TR", {}),
    ("x509_cert", "validity", json.dumps({"not_before": "2026-05-18T05:40:58Z", "not_after": "2027-06-19T05:40:58Z", "serial": "ab" * 16}), "TR", {}),
    ("password_hash", "salt", "$2b$13$9O0mDH4ScwIxWFMPExlLF5u8KJhw6JMj1ibKvakoeXK4eewEPAwn5", "TR", {}),
    ("vehicle", "wmi", json.dumps({"make": "Fiat", "year": 2020, "vin": "NMTJKA1F8GL342408"}), "TR", {}),
    ("mqtt_payload", "units", json.dumps({"readings": {"celsius": 4.56, "fahrenheit": 175.93}}), "TR", {}),
    ("useragent", "ua", "Mozilla/5.0 (Windows NT 11.0; Win64; x64) AppleWebKit/591.22 (KHTML, like Gecko) Chrome/124.0.1.2 Safari/591.22", "TR", {}),
]


@pytest.mark.parametrize("t,rid,bad,loc,kw", NEGATIVE, ids=[f"{n[0]}:{n[1]}" for n in NEGATIVE])
def test_rule_rejects_known_bad_value(t, rid, bad, loc, kw):
    fn = next(f for r, _x, _s, f in fw.RULES[t] if r == rid)
    assert fn(bad, loc, kw), f"rule {t}:{rid} accepted a known-bad value — it is vacuous: {bad!r}"
