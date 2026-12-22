"""
mock-jutsu — Reverse Regex Generator
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)

Parses a regex pattern into an AST via Python stdlib sre_parse and generates
a random string for it. Regular constructs match by construction. The others
(lookarounds, backreferences, flags ...) are checked with re.fullmatch before the
result is returned; a pattern that cannot be satisfied raises InvalidParameterError.

re.fullmatch can backtrack for hours on a hostile pattern and cannot be interrupted, so
servers must only accept patterns for which ``needs_matching`` is False.

Zero external dependencies: uses only sre_parse / sre_constants (stdlib).

Supported constructs:
  Literals          — 'abc', 'A'
  ANY (dot)         — '.' → random printable ASCII (no newline)
  IN (char class)   — '[a-z]', '[A-F0-9]', '[^abc]'
  Shorthand classes — \\d \\D \\w \\W \\s \\S
  MAX_REPEAT        — '+', '*', '?', '{n}', '{n,m}' (unbounded capped at _MAX_UNBOUNDED)
  SUBPATTERN        — '(abc)', '(?:abc)' (capturing & non-capturing groups)
  BRANCH            — 'a|b|c'
  AT anchors        — '^', '$' (produce no characters)
  NOT_LITERAL       — '[^x]' single-char negation
  GROUPREF          — '(a|b)-\\1', '(?P<x>..)(?P=x)', '(a)?(?(1)b|c)' (backreferences, conditionals)
  Lookarounds       — '(?=..)', '(?!..)', '(?<=..)', '(?<!..)', '\\b': satisfied by retrying
  Atomic/possessive — '(?>a+)', 'a++' (Python 3.11+)
"""

try:
    import re._parser as sre_parse      # Python 3.11+
    import re._constants as SC
except (ImportError, AttributeError):
    import sre_parse                     # Python 3.10 fallback
    import sre_constants as SC
from mockjutsu.errors import InvalidParameterError, UnknownDataTypeError
import random
import re
import string

# ── Character pools ───────────────────────────────────────────────────────────

_PRINTABLE = [chr(i) for i in range(33, 127)]   # 33–126: visible ASCII (no space, no DEL)
_PRINTABLE_SPACE = [chr(i) for i in range(32, 127)]  # includes space
_DIGITS = list(string.digits)
_UPPER = list(string.ascii_uppercase)
_LOWER = list(string.ascii_lowercase)
_WORD = list(string.ascii_letters + string.digits + '_')
_SPACE = [' ', '\t']
_NON_DIGIT = [c for c in _PRINTABLE_SPACE if c not in string.digits]
_NON_WORD = [c for c in _PRINTABLE_SPACE if c not in string.ascii_letters + string.digits + '_']
_NON_SPACE = [c for c in _PRINTABLE if True]  # printable non-space chars

_MAX_ATTEMPTS = 500      # tries for patterns with lookarounds before giving up
_MAX_OUTPUT = 10_000     # characters; protects against patterns like \d{100000000}
_MAX_STEPS = 100_000     # AST nodes visited; protects against nested repeats of nothing: (((){999}){999}){999}
_MAX_UNBOUNDED = 8  # cap for *, +, {n,} quantifiers with no upper bound

# ── Preset patterns used when no pattern is supplied ─────────────────────────

_PRESETS = [
    (r'\d{3}-\d{4}',          r'\d{3}-\d{4}'),
    (r'[A-Z]{2}\d{6}',        r'[A-Z]{2}\d{6}'),
    (r'[A-Fa-f0-9]{8}',       r'[A-Fa-f0-9]{8}'),
    (r'\d{2}/\d{2}/\d{4}',    r'\d{2}/\d{2}/\d{4}'),
    (r'[A-Z][a-z]{4,8}',      r'[A-Z][a-z]{4,8}'),
    (r'\w{8}',                 r'\w{8}'),
    (r'[A-Z0-9]{4}-[A-Z0-9]{4}', r'[A-Z0-9]{4}-[A-Z0-9]{4}'),
    (r'v\d+\.\d+\.\d+',       r'v\d+\.\d+\.\d+'),
    (r'[A-Z]{3}\d{4}',        r'[A-Z]{3}\d{4}'),
    (r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}'),
]


# ── Core generation functions ─────────────────────────────────────────────────

class _Groups(dict):
    """What each capturing group produced, and how many nodes were visited."""
    steps = 0


def _gen_sequence(nodes, groups) -> str:
    out = []
    size = 0
    for n in nodes:
        out.append(_gen_node(n, groups))
        size += len(out[-1])
        if size > _MAX_OUTPUT:
            raise InvalidParameterError(f"Regex pattern produces more than {_MAX_OUTPUT} characters")
    return ''.join(out)


_REPEATS = {SC.MAX_REPEAT, SC.MIN_REPEAT, getattr(SC, 'POSSESSIVE_REPEAT', None)}


def _gen_node(node, groups) -> str:
    """Text for one AST node; ``groups`` holds what each capturing group produced (for backreferences)."""
    groups.steps += 1
    if groups.steps > _MAX_STEPS:
        raise InvalidParameterError("Regex pattern repeats too often")
    op, av = node

    if op == SC.LITERAL:
        return chr(av)

    if op == SC.NOT_LITERAL:
        return random.choice([c for c in _PRINTABLE if ord(c) != av])

    if op == SC.ANY:
        return random.choice(_PRINTABLE)

    if op == SC.IN:
        return _gen_class(av)

    if op in _REPEATS:
        lo, hi, sub = av
        if lo > _MAX_OUTPUT:
            raise InvalidParameterError(f"Regex pattern produces more than {_MAX_OUTPUT} characters")
        count = random.randint(lo, lo + _MAX_UNBOUNDED if hi == SC.MAXREPEAT else min(hi, lo + _MAX_UNBOUNDED))
        return _gen_sequence((n for _ in range(count) for n in sub), groups)

    if op == SC.SUBPATTERN:
        # av = (group_id, add_flags, del_flags, pattern); group_id is None for (?:...)
        text = _gen_sequence(av[-1], groups)
        if av[0] is not None:
            groups[av[0]] = text
        return text

    if op == SC.BRANCH:
        return _gen_sequence(random.choice(av[1]), groups)

    if op == SC.GROUPREF:
        return groups.get(av, '')

    if op == SC.GROUPREF_EXISTS:
        group, yes, no = av
        return _gen_sequence(yes if group in groups else no or [], groups)

    if op == getattr(SC, 'ATOMIC_GROUP', None):
        return _gen_sequence(av, groups)

    if op in (SC.AT, SC.ASSERT, SC.ASSERT_NOT):
        return ''  # zero-width: ^ $ \\b and lookarounds are enforced by the re.fullmatch check

    raise InvalidParameterError(f"Unsupported regex construct {str(op).lower()}")


def _gen_class(av) -> str:
    """Generate one character matching a character class [...]."""
    negate = False
    pool = []

    for item_op, item_av in av:
        if item_op == SC.NEGATE:
            negate = True
        elif item_op == SC.LITERAL:
            pool.append(chr(item_av))
        elif item_op == SC.RANGE:
            lo, hi = item_av
            pool.extend(chr(c) for c in range(lo, min(hi, lo + 2000) + 1) if c >= 32 and c != 127)
        elif item_op == SC.CATEGORY:
            pool.extend(_cat_pool(item_av))

    if negate:
        pool = [c for c in _PRINTABLE if c not in pool]

    if not pool:
        raise InvalidParameterError("Regex character class has no printable character")
    return random.choice(pool)


def _cat_pool(cat) -> list:
    """Map sre_constants category to character pool."""
    _map = {
        SC.CATEGORY_DIGIT:         _DIGITS,
        SC.CATEGORY_NOT_DIGIT:     _NON_DIGIT,
        SC.CATEGORY_WORD:          _WORD,
        SC.CATEGORY_NOT_WORD:      _NON_WORD,
        SC.CATEGORY_SPACE:         _SPACE,
        SC.CATEGORY_NOT_SPACE:     _NON_SPACE,
        SC.CATEGORY_UNI_DIGIT:     _DIGITS,
        SC.CATEGORY_UNI_NOT_DIGIT: _NON_DIGIT,
        SC.CATEGORY_UNI_WORD:      _WORD,
        SC.CATEGORY_UNI_NOT_WORD:  _NON_WORD,
        SC.CATEGORY_UNI_SPACE:     _SPACE,
        SC.CATEGORY_UNI_NOT_SPACE: _NON_SPACE,
    }
    return _map.get(cat, _WORD)


def _is_regular(nodes) -> bool:
    """True if whatever _gen_sequence builds for these nodes matches them."""
    for op, av in nodes:
        if op in (SC.MAX_REPEAT, SC.MIN_REPEAT):
            ok = _is_regular(av[2])
        elif op == SC.SUBPATTERN:
            ok = not av[1] and not av[2] and _is_regular(av[3])
        elif op == SC.BRANCH:
            ok = all(_is_regular(branch) for branch in av[1])
        else:
            ok = op in (SC.LITERAL, SC.NOT_LITERAL, SC.ANY, SC.IN)
        if not ok:
            return False
    return True


def _parse(pattern: str):
    try:
        return sre_parse.parse(pattern), re.compile(pattern)
    except Exception:
        raise InvalidParameterError(f"Invalid regex pattern {pattern!r}") from None


def _needs_matching(parsed, compiled) -> bool:
    nodes = list(parsed)
    if nodes and nodes[0] == (SC.AT, SC.AT_BEGINNING):
        nodes = nodes[1:]
    if nodes and nodes[-1] == (SC.AT, SC.AT_END):
        nodes = nodes[:-1]
    return bool(compiled.flags & ~re.UNICODE) or not _is_regular(nodes)


def needs_matching(pattern: str) -> bool:
    """True if results must be checked with re.fullmatch, whose running time has no limit."""
    return _needs_matching(*_parse(pattern))


def generate_reverse_regex(pattern: str | None = None) -> str:
    """Generate a random string matching the given regex pattern.

    If no pattern is given, uses a built-in preset.
    Raises InvalidParameterError if the pattern is invalid or no match was found.
    """
    if pattern is None:
        pattern = random.choice(_PRESETS)[0]
    parsed, compiled = _parse(pattern)
    if not _needs_matching(parsed, compiled):
        return _gen_sequence(parsed, _Groups())
    for _ in range(_MAX_ATTEMPTS):
        text = _gen_sequence(parsed, _Groups())
        if compiled.fullmatch(text):
            return text
    raise InvalidParameterError(f"Could not generate a full match for regex pattern {pattern!r}")


# ── Generator class ───────────────────────────────────────────────────────────

class ReverseRegexGenerator:
    """Generates strings that match a given regular expression pattern."""

    def generate(self, data_type: str, **kwargs) -> str:
        if data_type == 'reverse_regex':
            pattern = kwargs.get('pattern', None)
            return generate_reverse_regex(pattern)
        raise UnknownDataTypeError(f"Unknown type '{data_type}'")
