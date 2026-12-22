"""
mock-jutsu — central parameter schema and validation.

Why this module exists (2026-12 audit): generators used to accept any keyword
and any value, then silently fall back to a default — ``network='mastercard'``
produced Visa numbers, ``currency='ltc'`` produced Bitcoin addresses,
``locale='ZZ'`` produced Turkish data, a typo such as ``netwrok=`` was ignored.

Every public entry point now goes through ``validate_params`` and
``normalise_locale``. Anything unknown raises ``InvalidParameterError``.

Adding a new keyword parameter to a generator? Register it in ``PARAM_SCHEMA``
(which types accept it) and, if it has a closed set of values, in
``_VALUE_RULES``. ``tests/test_param_validation.py`` scans the generator source
and fails if a ``kwargs.get('...')`` parameter is not registered here.
"""
from __future__ import annotations

import math
from datetime import date

from .errors import InvalidParameterError, check_choice

SUPPORTED_LOCALES = frozenset({'TR', 'US', 'UK', 'DE', 'FR', 'RU'})
_LOCALE_ALIASES = {'GB': 'UK'}


def normalise_locale(locale) -> str:
    """Return the canonical locale code or raise for unsupported locales."""
    loc = str(locale).strip().upper()
    loc = _LOCALE_ALIASES.get(loc, loc)
    if loc not in SUPPORTED_LOCALES:
        raise InvalidParameterError(
            f"Unsupported locale {locale!r}. Supported: {', '.join(sorted(SUPPORTED_LOCALES))} (GB is accepted as UK)"
        )
    return loc


# parameter name → data types that read it
PARAM_SCHEMA: dict[str, frozenset[str]] = {
    'network':     frozenset({'cardnum', '3ds_eci'}),
    'min':         frozenset({'age', 'balance'}),
    'max':         frozenset({'age', 'balance'}),
    'gender':      frozenset({'firstname', 'lastname', 'fullname', 'patronymic', 'cardowner'}),
    'currency':    frozenset({'crypto_address', 'tx_hash', 'block_hash'}),
    'words':       frozenset({'mnemonic'}),
    'carrier':     frozenset({'tracking_number'}),
    'amount':      frozenset({'psd2_consent'}),
    'pair':        frozenset({'forex_rate'}),
    'description': frozenset({'icd10'}),
    'secret':      frozenset({'signature'}),
    'payload':     frozenset({'signature'}),
    'algorithm':   frozenset({'hash'}),
    'format':      frozenset({'color'}),
    'start':       frozenset({'date_between'}),
    'end':         frozenset({'date_between'}),
    'strict':      frozenset({'swift_mt103', 'pain001', 'sepa_mandate'}),
    'pattern':     frozenset({'reverse_regex'}),
    'dims':        frozenset({'ai_embedding', 'ai_vector', 'ai_sparse_vector'}),
    'nnz':         frozenset({'ai_sparse_vector'}),
}

HASH_ALGORITHMS = frozenset({
    'md5', 'sha1', 'sha224', 'sha256', 'sha384', 'sha512',
    'sha3-224', 'sha3-256', 'sha3-384', 'sha3-512', 'crc32', 'adler32', 'crc16',
})
_CHOICES = {
    'currency':  frozenset({'btc', 'eth'}),
    'carrier':   frozenset({'usps', 'ups', 'fedex', 'dhl'}),
    'algorithm': HASH_ALGORITHMS,
    'format':    frozenset({'hex', 'rgb', 'hsl', 'name'}),
    'gender':    frozenset({'m', 'f', 'male', 'female', 'erkek', 'kadın'}),
}
_MNEMONIC_WORDS = frozenset({12, 15, 18, 21, 24})          # BIP-39
_DEFAULT_DIMS = {'ai_embedding': 1536, 'ai_vector': 384, 'ai_sparse_vector': 10000}


def _as_number(name, value, dt):
    try:
        num = math.nan if isinstance(value, bool) else float(value)
    except (TypeError, ValueError):
        num = math.nan
    if not math.isfinite(num):
        raise InvalidParameterError(f"{name} must be a number for '{dt}', got {value!r}")
    return num


def resolve_range(lo, hi, default_lo, default_hi):
    """Fill in the missing side of a numeric range so that the given side is always honoured.

    The default bound is used while it is compatible; otherwise the range keeps the default width
    on the requested side (min=99999999 → 99999999…+width, max=5 → 0…5).
    """
    width = default_hi - default_lo
    if lo is not None and hi is None:
        lo = float(lo)
        hi = default_hi if lo < default_hi else lo + width
    elif hi is not None and lo is None:
        hi = float(hi)
        lo = default_lo if hi > default_lo else (0.0 if hi >= 0 else hi - width)
    return (float(default_lo if lo is None else lo), float(default_hi if hi is None else hi))


def _as_int(name, value, dt):
    num = _as_number(name, value, dt)
    if num != int(num):
        raise InvalidParameterError(f"{name} must be a whole number for '{dt}', got {value!r}")
    return int(num)


def _as_bool(name, value, dt):
    if not isinstance(value, bool):
        raise InvalidParameterError(f"{name} must be true or false for '{dt}', got {value!r}")
    return value


def _as_date(name, value, dt):
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise InvalidParameterError(f"{name} must be an ISO date YYYY-MM-DD for '{dt}', got {value!r}") from None


def validate_params(dt: str, kwargs: dict) -> None:
    """Raise InvalidParameterError for unknown parameter names or invalid values."""
    for name in kwargs:
        accepted_by = PARAM_SCHEMA.get(name)
        if accepted_by is None or dt not in accepted_by:
            supported = sorted(k for k, types in PARAM_SCHEMA.items() if dt in types)
            raise InvalidParameterError(
                f"Parameter '{name}' is not supported for '{dt}'. "
                f"Supported: {', '.join(supported) if supported else 'none (only locale, prefix, mask)'}"
            )

    for name, value in kwargs.items():
        if name in _CHOICES:
            check_choice(name, str(value).strip().lower(), _CHOICES[name], dt)
        elif name == 'network':
            from .generators.financial import normalise_network
            normalise_network(value)
        elif name == 'words':
            n = _as_int(name, value, dt)
            if n not in _MNEMONIC_WORDS:
                raise InvalidParameterError(f"words must be one of 12, 15, 18, 21, 24 (BIP-39), got {value!r}")
        elif name in ('min', 'max'):
            _as_number(name, value, dt)
        elif name == 'amount':
            if _as_number(name, value, dt) <= 0:
                raise InvalidParameterError(f"amount must be positive, got {value!r}")
        elif name == 'dims':
            if _as_int(name, value, dt) < 1:
                raise InvalidParameterError(f"dims must be >= 1, got {value!r}")
        elif name == 'nnz':
            nnz = _as_int(name, value, dt)
            dims = _as_int('dims', kwargs.get('dims', _DEFAULT_DIMS[dt]), dt)
            if not 1 <= nnz <= dims:
                raise InvalidParameterError(f"nnz must be between 1 and dims ({dims}), got {value!r}")
        elif name in ('strict', 'description'):
            _as_bool(name, value, dt)
        elif name in ('start', 'end'):
            _as_date(name, value, dt)
        elif name in ('secret', 'payload', 'pattern', 'pair'):
            if not isinstance(value, str) or not value:
                raise InvalidParameterError(f"{name} must be a non-empty string for '{dt}'")

    if 'min' in kwargs and 'max' in kwargs and float(kwargs['min']) > float(kwargs['max']):
        raise InvalidParameterError(f"min ({kwargs['min']}) must not exceed max ({kwargs['max']}) for '{dt}'")
    if 'start' in kwargs and 'end' in kwargs and str(kwargs['start']) > str(kwargs['end']):
        raise InvalidParameterError(f"start ({kwargs['start']}) must not be after end ({kwargs['end']})")
