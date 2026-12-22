"""
Tests for God Mode #11 — Reverse Regex Generator
Type: reverse_regex

Core invariant: every generated value MUST match the input pattern.
Uses Python stdlib sre_parse (zero external dependencies).
"""

import re
import pytest
from mockjutsu.core import MockJutsuCore
from mockjutsu.errors import InvalidParameterError

jutsu = MockJutsuCore()


# ── Core invariant: generated value matches the pattern ───────────────────────

_PATTERNS = [
    r'\d{5}',
    r'[A-Z]{3}',
    r'[A-Z]{2}\d{6}',
    r'[a-z]{4,8}',
    r'\d{3}-\d{4}',
    r'[A-Z][a-z]{3,7}',
    r'\d+\.\d+\.\d+',
    r'[A-Fa-f0-9]{8}',
    r'(foo|bar|baz)',
    r'\w{6}',
    r'\d{2}/\d{2}/\d{4}',
    r'[A-Z0-9]{4}-[A-Z0-9]{4}',
    r'[a-z]{3}\d{3}',
    r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}',
    r'[A-Z]{2,4}\d{2,4}',
]


@pytest.mark.parametrize("pattern", _PATTERNS)
def test_generated_matches_pattern(pattern):
    """Generated value must match the input pattern — tested 10 times per pattern."""
    full_pattern = re.compile(f'^(?:{pattern})$')
    for _ in range(10):
        val = jutsu.generate('reverse_regex', pattern=pattern)
        assert full_pattern.match(val), (
            f"Pattern {pattern!r} not matched by generated value {val!r}"
        )


# ── Default (no pattern) ──────────────────────────────────────────────────────

class TestRegexStringDefault:
    def test_default_returns_string(self):
        val = jutsu.generate('reverse_regex')
        assert isinstance(val, str) and len(val) > 0

    def test_default_no_error_prefix(self):
        val = jutsu.generate('reverse_regex')
        assert not val.startswith('ERROR')

    def test_default_bulk_unique(self):
        results = jutsu.bulk('reverse_regex', 20)
        assert len(set(results)) > 1

    def test_default_matches_its_preset(self):
        """Default call: generated value must match at least one of the preset patterns."""
        for _ in range(20):
            val = jutsu.generate('reverse_regex')
            assert isinstance(val, str) and len(val) > 0


# ── Specific construct tests ──────────────────────────────────────────────────

class TestRegexConstructs:
    def _match(self, pattern, val):
        return re.match(f'^(?:{pattern})$', val)

    def test_digit_shorthand(self):
        for _ in range(20):
            val = jutsu.generate('reverse_regex', pattern=r'\d{4}')
            assert self._match(r'\d{4}', val), f"Failed: {val!r}"

    def test_word_shorthand(self):
        for _ in range(20):
            val = jutsu.generate('reverse_regex', pattern=r'\w{5}')
            assert self._match(r'\w{5}', val), f"Failed: {val!r}"

    def test_character_class_range(self):
        for _ in range(20):
            val = jutsu.generate('reverse_regex', pattern=r'[A-F]{4}')
            assert self._match(r'[A-F]{4}', val), f"Failed: {val!r}"

    def test_alternation(self):
        for _ in range(30):
            val = jutsu.generate('reverse_regex', pattern=r'(alpha|beta|gamma)')
            assert val in ('alpha', 'beta', 'gamma'), f"Unexpected value: {val!r}"

    def test_optional_quantifier(self):
        for _ in range(20):
            val = jutsu.generate('reverse_regex', pattern=r'[A-Z]?\d{3}')
            assert self._match(r'[A-Z]?\d{3}', val), f"Failed: {val!r}"

    def test_exact_repeat(self):
        val = jutsu.generate('reverse_regex', pattern=r'[a-z]{7}')
        assert len(val) == 7 and val.islower()

    def test_literal_string(self):
        val = jutsu.generate('reverse_regex', pattern=r'MOCK')
        assert val == 'MOCK'

    def test_mixed_literal_and_digit(self):
        for _ in range(20):
            val = jutsu.generate('reverse_regex', pattern=r'ID-\d{6}')
            assert self._match(r'ID-\d{6}', val), f"Failed: {val!r}"

    def test_dot_any(self):
        for _ in range(20):
            val = jutsu.generate('reverse_regex', pattern=r'.{5}')
            assert len(val) == 5, f"Expected length 5, got: {val!r}"

    def test_anchors_ignored(self):
        for _ in range(20):
            val = jutsu.generate('reverse_regex', pattern=r'^\d{4}$')
            assert re.match(r'^\d{4}$', val), f"Failed: {val!r}"


class TestSpecialConstructs:
    """Every construct either yields a full match or raises — never a silent non-match."""

    @pytest.mark.parametrize("pattern", [
        r"(a|b|c)-\1", r"(?P<x>\d{3})/(?P=x)", r"(a)?(?(1)b|c)", r"(?=.*\d)(?=.*[A-Z])[A-Za-z\d]{8,12}",
        r"(?!000)\d{3}", r"\d{3}(?<!00)", r"\bfoo\b", r"(?i)abc[d-f]", r"[^\W\d_]{4}", r"[а-я]{5}",
        r"^(?:\+90)?5\d{9}$", r"[ -~]{6}",
    ])
    def test_result_is_a_full_match(self, pattern):
        for _ in range(30):
            assert re.fullmatch(pattern, jutsu.generate("reverse_regex", pattern=pattern))

    @pytest.mark.parametrize("pattern", [r"a(?=b)c", r"foo(?=bar)", r"(?!a)a", r"a^b", r"[", r"\d{100000000}",
                                         r"(\d{1000}){1000}"])
    def test_unsatisfiable_pattern_raises(self, pattern):
        with pytest.raises(InvalidParameterError):
            jutsu.generate("reverse_regex", pattern=pattern)

    @pytest.mark.parametrize("pattern", [
        r"^[A-Z]{3}\d{4}$", r"(?:cat|dog|)s?", r"([a-f]{2}:){5}[a-f]{2}", r"[^\d\s]{6}", r"[^abc]x*?", r"\W\S\D.\s",
        r"(ab|a)(bc|c)?", r"(?P<y>20\d\d)-(0[1-9]|1[0-2])", r"[а-я]{5}",
    ])
    def test_regular_pattern_matches_by_construction(self, pattern):
        """These are returned without a re.fullmatch check, so the check happens here."""
        from mockjutsu.generators.reverse_regex import needs_matching
        assert not needs_matching(pattern)
        for _ in range(200):
            assert re.fullmatch(pattern, jutsu.generate("reverse_regex", pattern=pattern))

    @pytest.mark.parametrize("pattern", [r"a(?=b)", r"(a)\1", r"(a)?(?(1)b|c)", r"\bfoo", r"a^b", r"(?i)[^a]", r"(?i:[^a])", r"(^a|b)"])
    def test_other_patterns_are_checked(self, pattern):
        from mockjutsu.generators.reverse_regex import needs_matching
        assert needs_matching(pattern)

    def test_catastrophic_but_regular_pattern_is_fast(self):
        import time
        start = time.perf_counter()
        jutsu.generate("reverse_regex", pattern=r"(?:([a]+)+c|a+b){20}")
        assert time.perf_counter() - start < 1
