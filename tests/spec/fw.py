"""Rule registry. A rule returns None when a sample satisfies it, otherwise a short reason.

Every rule names the standard / document it was written from. Rules must never import a
constant, table or helper from ``mockjutsu`` — that would make the check circular.
"""
import json
import pathlib
from collections import defaultdict

DATA = pathlib.Path(__file__).with_name("data")
RULES = defaultdict(list)   # type -> [(rid, text, source, fn)]
VARIANTS = {}               # type -> [kwargs, ...]
CLASS = {}                  # type -> reason no external standard applies


def rule(types, rid, text, source):
    if isinstance(types, str):
        types = [types]

    def deco(fn):
        for t in types:
            RULES[t].append((rid, text, source, fn))
        return fn
    return deco


def no_standard(types, note):
    for t in (types if isinstance(types, (list, tuple, set)) else [types]):
        CLASS[t] = note


def variants(t, kws):
    VARIANTS[t] = kws


def as_obj(v):
    if isinstance(v, (dict, list)):
        return v
    try:
        return json.loads(v)
    except Exception:
        return v


def data_lines(name):
    return [l.strip() for l in (DATA / name).read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]
