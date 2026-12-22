"""
Guards against the "silent fallback" bug class (2026-12 audit).

`network='mastercard'` used to produce Visa numbers, `currency='ltc'` Bitcoin
addresses, `locale='ZZ'` Turkish data, and typos like `netwrok=` were ignored.
These tests run over EVERY registered type, so a new type or a new parameter is
covered automatically — and the schema-completeness test fails if a generator
starts reading a parameter that is not registered in mockjutsu/params.py.
"""
import re
from pathlib import Path

import pytest
from click.testing import CliRunner
from fastapi.testclient import TestClient

from mockjutsu.api.main import app
from mockjutsu.cli import main
from mockjutsu.core import ALL_TYPES, MockJutsuCore
from mockjutsu.errors import InvalidParameterError, UnknownDataTypeError
from mockjutsu.params import PARAM_SCHEMA, SUPPORTED_LOCALES

jutsu = MockJutsuCore()
SRC = Path(__file__).resolve().parents[1] / 'src' / 'mockjutsu'
TYPES = sorted(ALL_TYPES)


# ── every type × every locale works; invalid locale / unknown kwarg raise ─────

@pytest.mark.parametrize('dt', TYPES)
def test_every_type_every_supported_locale(dt):
    for loc in sorted(SUPPORTED_LOCALES):
        assert jutsu.generate(dt, locale=loc) is not None


@pytest.mark.parametrize('dt', TYPES)
def test_every_type_rejects_unsupported_locale(dt):
    with pytest.raises(InvalidParameterError, match='Unsupported locale'):
        jutsu.generate(dt, locale='ZZ')


@pytest.mark.parametrize('dt', TYPES)
def test_every_type_rejects_unknown_parameter(dt):
    with pytest.raises(InvalidParameterError, match='not supported'):
        jutsu.generate(dt, netwrok='amex')        # deliberate typo


def test_gb_is_accepted_as_uk():
    assert jutsu.generate('iban', locale='GB').startswith('GB')


@pytest.mark.parametrize('name', sorted(PARAM_SCHEMA))
def test_parameter_rejected_by_types_that_do_not_read_it(name):
    outsider = next(t for t in TYPES if t not in PARAM_SCHEMA[name])
    with pytest.raises(InvalidParameterError, match='not supported'):
        jutsu.generate(outsider, **{name: 'x'})


# ── schema completeness: the source is the oracle ─────────────────────────────

def _params_read_by_generators() -> set:
    found = set()
    for f in (SRC / 'generators').glob('*.py'):
        found |= set(re.findall(r"kwargs\.(?:get|pop)\(\s*['\"]([a-z_]+)['\"]", f.read_text(encoding='utf-8')))
    return found - {'locale'}


def test_every_parameter_a_generator_reads_is_registered():
    missing = _params_read_by_generators() - set(PARAM_SCHEMA)
    assert not missing, f'Register these in mockjutsu/params.py PARAM_SCHEMA: {sorted(missing)}'


def test_no_dead_parameters_in_schema():
    dead = set(PARAM_SCHEMA) - _params_read_by_generators()
    assert not dead, f'PARAM_SCHEMA lists parameters no generator reads: {sorted(dead)}'


def test_schema_only_names_real_types():
    for name, types in PARAM_SCHEMA.items():
        assert types <= ALL_TYPES, f'{name}: unknown types {sorted(types - ALL_TYPES)}'


def test_no_error_strings_returned_anywhere():
    """Errors are exceptions. Returning 'ERROR: ...' as data is banned."""
    offenders = []
    for f in SRC.rglob('*.py'):
        for i, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
            if re.search(r"""return\s+f?["']ERROR""", line):
                offenders.append(f'{f.name}:{i}')
    assert not offenders, offenders


# ── enumerated values: each allowed value works, anything else raises ────────

_ENUMS = [
    ('crypto_address', 'currency', ['btc', 'eth', 'BTC'], ['ltc', 'doge', 'ethereum', 'xyz']),
    ('tx_hash', 'currency', ['btc', 'eth'], ['sol']),
    ('tracking_number', 'carrier', ['usps', 'ups', 'fedex', 'dhl', 'UPS'], ['royalmail', 'aras', 'xyz']),
    ('hash', 'algorithm', ['md5', 'sha1', 'sha224', 'sha256', 'sha384', 'sha512', 'sha3-224',
                           'sha3-256', 'sha3-384', 'sha3-512', 'crc32', 'adler32', 'crc16'],
     ['sha3_256', 'blake2b', 'sha-256', 'xyz']),
    ('color', 'format', ['hex', 'rgb', 'hsl', 'name'], ['json', 'cmyk']),
    ('mnemonic', 'words', [12, 15, 18, 21, 24], [0, 13, 100]),
    ('firstname', 'gender', ['m', 'f', 'male', 'female', 'MALE', 'erkek', 'kadın'], ['x', 'other']),
]


@pytest.mark.parametrize('dt,param,good,bad', _ENUMS, ids=[f'{e[0]}-{e[1]}' for e in _ENUMS])
def test_enum_values(dt, param, good, bad):
    for v in good:
        assert jutsu.generate(dt, **{param: v})
    for v in bad:
        with pytest.raises(InvalidParameterError):
            jutsu.generate(dt, **{param: v})


def test_crypto_currency_is_honoured():
    assert jutsu.generate('crypto_address', currency='eth').startswith('0x')
    assert jutsu.generate('crypto_address', currency='btc')[0] in '13b'


_EXPECTED_HASH_HEX_LEN = {'md5': 32, 'sha1': 40, 'sha224': 56, 'sha256': 64, 'sha384': 96, 'sha512': 128,
                          'sha3-224': 56, 'sha3-256': 64, 'sha3-384': 96, 'sha3-512': 128,
                          'crc32': 8, 'adler32': 8, 'crc16': 4}


@pytest.mark.parametrize('algo,length', sorted(_EXPECTED_HASH_HEX_LEN.items()))
def test_hash_length_matches_algorithm(algo, length):
    assert len(jutsu.generate('hash', algorithm=algo)) == length


def test_forex_pairs():
    assert 1.0 <= float(jutsu.generate('forex_rate', pair='EUR/USD')) <= 1.2
    assert 1.0 <= float(jutsu.generate('forex_rate', pair='EURUSD')) <= 1.2
    inv = float(jutsu.generate('forex_rate', pair='USD/EUR'))   # derived inverse
    assert 0.8 <= inv <= 1.0
    for bad in ['XXX/YYY', 'bozuk', 'EUR/EUR']:
        with pytest.raises(InvalidParameterError):
            jutsu.generate('forex_rate', pair=bad)


@pytest.mark.parametrize('kw', [
    {'min': 80, 'max': 18}, {'min': 'abc'},
])
def test_numeric_bounds(kw):
    with pytest.raises(InvalidParameterError):
        jutsu.generate('age', **kw)


@pytest.mark.parametrize('kw', [
    {'start': '2025-01-01', 'end': '2020-01-01'}, {'start': 'bozuk'},
])
def test_date_between_bounds(kw):
    with pytest.raises(InvalidParameterError):
        jutsu.generate('date_between', **kw)


@pytest.mark.parametrize('kw', [{'dims': 0}, {'dims': -5}, {'dims': 'abc'}])
def test_ai_dims(kw):
    with pytest.raises(InvalidParameterError):
        jutsu.generate('ai_embedding', **kw)


def test_ai_sparse_nnz_cannot_exceed_dims():
    with pytest.raises(InvalidParameterError):
        jutsu.generate('ai_sparse_vector', dims=10, nnz=11)


def test_invalid_regex_raises():
    with pytest.raises(InvalidParameterError):
        jutsu.generate('reverse_regex', pattern='[')


# ── bulk / template / export ─────────────────────────────────────────────────

def test_bulk_count_validation():
    assert jutsu.bulk('uuid', count=0) == []
    for bad in (-1, 'abc', 2.5):
        with pytest.raises(InvalidParameterError):
            jutsu.bulk('uuid', count=bad)


def test_template_unknown_type_raises_before_generating():
    with pytest.raises(UnknownDataTypeError, match='bilinmeyen_tip'):
        jutsu.template({'a': 'tckn', 'b': 'bilinmeyen_tip'}, count=1)


@pytest.mark.parametrize('fmt', ['xml', 'xyz'])
def test_export_unknown_format_raises(fmt):
    with pytest.raises(InvalidParameterError):
        jutsu.export({'id': 'uuid'}, count=1, format=fmt)


@pytest.mark.parametrize('table', ['x; DROP TABLE users;--', '1abc', 'a b', ''])
def test_export_sql_rejects_bad_identifiers(table):
    with pytest.raises(InvalidParameterError):
        jutsu.export({'id': 'uuid'}, count=1, format='sql', table=table)


def test_export_sql_rejects_bad_column_names():
    with pytest.raises(InvalidParameterError):
        jutsu.export({'id; DROP': 'uuid'}, count=1, format='sql')


# ── interfaces surface the errors ────────────────────────────────────────────

_client = TestClient(app)


def test_api_unknown_type_is_404():
    r = _client.get('/generate/xyz_unknown')
    assert r.status_code == 404 and r.json()['status'] == 'error'


@pytest.mark.parametrize('query', ['network=xyz', 'locale=ZZ', 'words=13', 'carrier=aras'])
def test_api_invalid_parameter_is_422(query):
    dt = {'network': 'cardnum', 'locale': 'tckn', 'words': 'mnemonic', 'carrier': 'tracking_number'}[query.split('=')[0]]
    r = _client.get(f'/generate/{dt}?{query}')
    assert r.status_code == 422, r.text
    assert r.json()['status'] == 'error'


@pytest.mark.parametrize('args', [
    ['generate', 'cardnum', '--network', 'xyz'],
    ['generate', 'tckn', '--locale', 'ZZ'],
    ['generate', 'mnemonic', '--words', '13'],
    ['generate', 'tckn', '--network', 'visa'],      # parameter the type does not read
])
def test_cli_invalid_input_exits_1(args):
    r = CliRunner().invoke(main, args)
    assert r.exit_code == 1, r.output
    assert r.output.startswith('Error:')


# ── defence in depth: generators called directly (bypassing core) also raise ──
# (found by mutation testing: a generator-level silent fallback was invisible
#  because core validation rejected the value first)

def test_generators_reject_bad_values_without_core():
    from mockjutsu.generators.ecommerce import EcommerceGenerator
    from mockjutsu.generators.financial import FinancialGenerator
    from mockjutsu.generators.financial_markets import FinancialMarketsGenerator
    from mockjutsu.generators.meta import MetaGenerator
    cases = [
        (lambda: MetaGenerator().generate('hash', algorithm='xyz'), InvalidParameterError),
        (lambda: MetaGenerator().generate('color', format='cmyk'), InvalidParameterError),
        (lambda: MetaGenerator().generate('date_between', start='2025-01-01', end='2020-01-01'), InvalidParameterError),
        (lambda: EcommerceGenerator().generate('tracking_number', carrier='aras'), InvalidParameterError),
        (lambda: FinancialGenerator().generate('cardnum', network='xyz'), InvalidParameterError),
        (lambda: FinancialMarketsGenerator().generate('forex_rate', pair='XXX/YYY'), InvalidParameterError),
        (lambda: MetaGenerator().generate('no_such_type'), UnknownDataTypeError),
    ]
    for call, exc in cases:
        with pytest.raises(exc):
            call()
