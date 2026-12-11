"""
Check samples produced by another implementation (Java library, JMeter plugin) against the same
spec rules — the standard is the oracle, never the Python output.

Input: JSON Lines, one object per sample: {"t": type, "l": locale, "v": value} or {"t", "l", "err"}.
Usage (from the mock-jutsu-api repo root):
    python -m tests.spec.port_check samples.jsonl [--types-from-python]

Exit code 1 if any rule fails (except KNOWN_GAPS) or a value is not valid JSON where JSON is expected.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # tests/ → import spec.*

from spec import fw, rules_fin, rules_id, rules_tech, rules_extra  # noqa: E402,F401
from spec.known_gaps import KNOWN_GAPS  # noqa: E402

SKIP_RULES = {("signature", "unique")}  # compares two calls of the Python generator


def main(path, require_all=False):
    fails, unsupported, nonjson = {}, set(), set()
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        t, loc = r["t"], r["l"]
        if "err" in r:
            unsupported.add(t)
            continue
        v = r["v"]
        if v[:2] in ("{'", "[{") and "'" in v[:3]:
            nonjson.add(t)                      # Python-repr / non-JSON structured output
        for rid, _text, _src, fn in fw.RULES.get(t, []):
            if (t, rid) in KNOWN_GAPS or (t, rid) in SKIP_RULES:
                continue
            try:
                why = fn(v, loc, {})
            except Exception as e:
                why = f"rule crashed: {type(e).__name__}: {e}"
            if why:
                fails.setdefault((t, rid), f"[{loc}] {why} :: {v[:140]}")
    for (t, rid), why in sorted(fails.items()):
        print(f"FAIL {t}:{rid} {why}")
    for t in sorted(nonjson):
        print(f"FAIL {t}:json structured value is not JSON (Python repr?)")
    print(f"--- {len(fails)} failing rule(s), {len(nonjson)} non-JSON type(s), {len(unsupported)} unsupported type(s)")
    if require_all and unsupported:
        print("unsupported:", sorted(unsupported))
    return 1 if fails or nonjson else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], "--require-all" in sys.argv))
