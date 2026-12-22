"""
Mutation check for the spec-rule suite.

Re-introduces each bug found in the 2026-12 audits, runs the matching tests in
tests/test_spec_rules.py and expects them to FAIL. A mutant that survives means a rule is
too weak to catch the bug it was written for (exactly how the original card-network bug and
the checksum-only "validated" badges slipped through). Every mutant is reverted afterwards.

Usage:  python scripts/mutation_check.py        (exit 1 if any mutant survives)
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
G = ROOT / "src" / "mockjutsu"

# (description, file, correct code, buggy code, type under test)
MUTANTS = [
    ("card: unknown network falls back to Visa", G / "generators/financial.py",
     "lo, hi, width = random.choice(cfg[\"ranges\"])", "lo, hi, width = (4, 4, 1)", "cardnum"),
    ("PIN Format 3 fill 0–9", G / "generators/hardware.py",
     "fill_digits = [random.randint(0xA, 0xF) for _ in range(fill_count)]",
     "fill_digits = [random.randint(0, 9) for _ in range(fill_count)]", "pin_block_fmt3"),
    ("SEPA QR text in RF line", G / "generators/financial.py",
     'return f"BCD\\n002\\n1\\nSCT\\n{bic}\\n{name}\\n{iban}\\nEUR{amount}\\n\\n{structured}\\n{text}\\n"',
     'return f"BCD\\n002\\n1\\nSCT\\n{bic}\\n{name}\\n{iban}\\nEUR{amount}\\n\\n{text or structured}\\n\\n"', "sepa_qr"),
    ("FR RIB key", G / "algorithms.py",
     'return f"{97 - (89 * int(bank) + 15 * int(branch) + 3 * int(acc)) % 97:02d}"',
     'return f"{(89 * int(bank) + 15 * int(branch) + 3 * int(acc)) % 97:02d}"', "iban"),
    ("NACHA debit total", G / "generators/payments.py",
     '+ hash_total + "0" * 12 + str(amount_cents).zfill(12)',
     "+ hash_total + str(amount_cents).zfill(12) + str(amount_cents).zfill(12)", "nacha_ach"),
    ("RVNR weights", G / "algorithms.py",
     "weights = (2, 1, 2, 5, 7, 1, 2, 1, 2, 1, 2, 1)", "weights = (2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1)", "rvn"),
    ("cardholder name keeps national letters", G / "core.py",
     'name = _re.sub(r"[^A-Z .\\-/\']", "", to_ascii(str(fullname)).upper())', "name = str(fullname).upper()", "cardowner"),
    ("expired card expiry", G / "generators/financial.py",
     "m = now.year * 12 + (now.month - 1) + random.randint(1, 60)",
     "m = now.year * 12 + (now.month - 1) + random.randint(-11, 60)", "expiry"),
    ("camt.053 non-IBAN inside <IBAN>", G / "generators/bank_statement.py",
     "    if account[:2].isalpha():\n        return f'<IBAN>{account}</IBAN>'",
     "    if True:\n        return f'<IBAN>{account}</IBAN>'", "camt053"),
    ("ISIN with random NSIN", G / "generators/financial_markets.py",
     "        payload = cc + self._isin_body(locale)",
     "        payload = cc + ''.join(random.choice('0123456789') for _ in range(9))", "isin"),
    ("NANP area code 555", G / "generators/communication.py",
     '"US": {"prefix": "+1",  "carriers": {"212": 7,', '"US": {"prefix": "+1",  "carriers": {"555": 7,', "phone"),
    ("NPI first digit 0–9", G / "generators/health.py",
     "base = [random.choice((1, 2))]", "base = [random.randrange(10)]", "npi"),
    ("UBL invoice number not in GİB form", G / "generators/ubl.py",
     'return f"{unit}{year}{random.randint(1, 999999999):09d}"',
     'return f"INV-{year}-{random.randint(1, 999999999):09d}"', "ubl_invoice"),
    ("ECDSA certificate with RSA key size", G / "generators/security.py",
     '("ecdsa-with-SHA256", [256], [', '("ecdsa-with-SHA256", [2048], [', "x509_cert"),
    ("e-mail at a real domain", G / "generators/communication.py",
     '"TR": ["posta.example.com",', '"TR": ["posta.com",', "email"),
]


def main() -> int:
    survived = []
    for name, path, good, bad, t in MUTANTS:
        src = path.read_text(encoding="utf-8")
        if good not in src:
            print(f"SETUP  {name}: anchor not found in {path.name} — update this script")
            survived.append(name)
            continue
        path.write_text(src.replace(good, bad, 1), encoding="utf-8")
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pytest", "tests/test_spec_rules.py", "-q", "-p", "no:cacheprovider",
                 "--override-ini=addopts=", "-k", f"{t}-"],
                cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                # no .pyc: a mutant of the same size written within the same second would
                # otherwise run from the cache of the code before it
                env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"})
        finally:
            path.write_text(src, encoding="utf-8")
        caught = r.returncode != 0
        tail = (r.stdout.strip().splitlines() or ["?"])[-1]
        print(f"{'CAUGHT ' if caught else 'SURVIVED'} {name}  ({tail})")
        if not caught:
            survived.append(name)
    print(f"\n{len(MUTANTS) - len(survived)}/{len(MUTANTS)} mutants caught")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
