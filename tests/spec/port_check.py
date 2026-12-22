"""
Check samples produced by another implementation (Java library, JMeter plugin) against the same
spec rules — the standard is the oracle, never the Python output.

Usage (from the mock-jutsu-api repo root):
    python tests/spec/port_check.py samples.jsonl
        One object per sample: {"t": type, "l": locale, "v": value} or {"t", "l", "err"}; an optional
        "m" holds the port's masked form of the value.
    python tests/spec/port_check.py --params params.jsonl [TYPE ...]
        Output of "SpecDump.java --params" for the cases of param_cases.py: {"c": id, "v": value} or {"c": id, "err"}.
        TYPE: the port has no parameter for this type; then it must say so instead of ignoring it.

Exit code 1 if any rule fails (except KNOWN_GAPS), a value is not JSON where JSON is expected, a type
could not be generated, or a type is missing. Missing types used to be a mere remark, which hid three
broken wallet types behind an incomplete class path for a month.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # tests/ → import spec.*

from spec import fw, rules_fin, rules_id, rules_tech, rules_extra  # noqa: E402,F401
from spec.known_gaps import KNOWN_GAPS  # noqa: E402
from spec.param_cases import CASES, INVALID, PORT_ONLY, port_rows  # noqa: E402
from mockjutsu.core import ALL_TYPES  # noqa: E402
from mockjutsu.masker import apply_mask  # noqa: E402

SKIP_RULES = {("signature", "unique")}  # compares two calls of the Python generator


def main(path):
    fails, errors, seen = {}, {}, set()
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        t, loc = r["t"], r["l"]
        seen.add(t)
        if "err" in r:
            errors.setdefault(t, f"[{loc}] {r['err'][:160]}")
            continue
        v = r["v"]
        if v[:2] in ("{'", "[{") and "'" in v[:3]:
            fails.setdefault((t, "json"), "structured value is not JSON (Python repr?)")
        if "m" in r and r["m"] != apply_mask(t, v):
            fails.setdefault((t, "mask"), f"[{loc}] masked as {r['m'][:70]!r}, contract is {apply_mask(t, v)[:70]!r}")
        for rid, _text, _src, fn in fw.RULES.get(t, []):
            if (t, rid) in KNOWN_GAPS or (t, rid) in SKIP_RULES:
                continue
            try:
                why = fn(v, loc, {})
            except Exception as e:
                why = f"rule crashed: {type(e).__name__}: {e}"
            if why:
                fails.setdefault((t, rid), f"[{loc}] {why} :: {v[:140]}")
    for t in set(ALL_TYPES) - seen:
        errors[t] = "no sample in the dump"
    for (t, rid), why in sorted(fails.items()):
        print(f"FAIL {t}:{rid} {why}")
    for t, why in sorted(errors.items()):
        print(f"FAIL {t}:generate {why}")
    print(f"--- {len(seen)} types, {len(fails)} failing rule(s), {len(errors)} type(s) not generated")
    return 1 if fails or errors else 0


def main_params(path, not_offered=()):
    """Did the port honour every qualifier, and refuse the invalid ones?"""
    got, refused = {}, {}
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if "err" in r:
            refused[r["c"]] = r["err"]
        else:
            got.setdefault(r["c"], []).append(r["v"])
    checks = {c["id"]: c["check"] for c in CASES}
    checks.update({20000 + i: check for i, (_t, _q, check) in enumerate(PORT_ONLY)})
    failed = 0
    rows = [row for row in port_rows() if row[0] < 20000 or row[0] in got or row[0] in refused]
    for cid, t, loc, q in rows:
        if 10000 <= cid < 20000 or (t in not_offered and q):
            why = f"invalid value accepted: {got[cid][0][:60]!r}" if cid in got else None if cid in refused else "not run"
        elif cid in refused:
            why = "refused: " + refused[cid][:140]
        elif cid not in got:
            why = "not run"
        else:
            bad = [v for v in got[cid] if not _passes(checks[cid], v)]
            why = f"{len(bad)}/{len(got[cid])} wrong, e.g. {bad[0][:80]!r}" if bad else None
        if why:
            failed += 1
            print(f"FAIL {t}:{q} [{loc}] {why}")
    print(f"--- {len(rows)} parameter case(s), {failed} failing; {len(INVALID)} of them invalid on purpose")
    return 1 if failed else 0


def _passes(check, value):
    try:
        return bool(check(value))
    except Exception:
        return False


if __name__ == "__main__":
    if sys.argv[1] == "--params":
        sys.exit(main_params(sys.argv[2], sys.argv[3:]))
    sys.exit(main(sys.argv[1]))
