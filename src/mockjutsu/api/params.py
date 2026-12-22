"""
Generator query parameters shared by every REST endpoint.

One definition on purpose: ``/bulk`` used to declare fewer parameters than
``/generate`` and FastAPI drops undeclared ones without a word, so
``/bulk/cardnum?network=mastercard`` returned Visa numbers. Undeclared
parameters are now rejected as well.
"""
from typing import Optional

from fastapi import Query, Request

from mockjutsu.errors import InvalidParameterError
from mockjutsu.generators.reverse_regex import needs_matching


def generator_params(
    request: Request,
    locale:    Optional[str]   = Query(None, description="TR · UK · US · DE · FR · RU"),
    prefix:    Optional[str]   = Query(None, max_length=100, description="Text put in front of the value"),
    network:   Optional[str]   = Query(None, description="visa · mastercard (mc) · amex · diners · discover · jcb · unionpay · maestro · mir · troy · rupay"),
    currency:  Optional[str]   = Query(None, description="btc · eth"),
    carrier:   Optional[str]   = Query(None, description="usps · ups · fedex · dhl"),
    algorithm: Optional[str]   = Query(None, description="md5 · sha1 · sha224 · sha256 · sha384 · sha512 · sha3-224/256/384/512 · crc32 · adler32 · crc16"),
    gender:    Optional[str]   = Query(None, description="male · female"),
    min:       Optional[float] = Query(None, description="Minimum value for age / balance"),
    max:       Optional[float] = Query(None, description="Maximum value for age / balance"),
    amount:    Optional[float] = Query(None, description="Payment amount for psd2_consent"),
    words:     Optional[int]   = Query(None, description="Word count for mnemonic: 12 · 15 · 18 · 21 · 24"),
    pattern:   Optional[str]   = Query(None, max_length=200, description="Regex pattern for reverse_regex — e.g. [A-Z]{3}\\d{4}"),
    dims:      Optional[int]   = Query(None, le=4096, description="Vector dimensions for ai_embedding / ai_vector / ai_sparse_vector"),
    nnz:       Optional[int]   = Query(None, le=4096, description="Non-zero entries for ai_sparse_vector"),
    secret:    Optional[str]   = Query(None, max_length=1024, description="HMAC signing key for signature"),
    payload:   Optional[str]   = Query(None, max_length=10000, description="Message to sign for signature"),
    format:    Optional[str]   = Query(None, description="Color output format: hex · rgb · hsl · name"),
    start:     Optional[str]   = Query(None, description="Start date YYYY-MM-DD for date_between"),
    end:       Optional[str]   = Query(None, description="End date YYYY-MM-DD for date_between"),
    pair:      Optional[str]   = Query(None, description="FX pair for forex_rate — e.g. EURUSD"),
    description: Optional[bool] = Query(None, description="icd10: add the diagnosis text"),
    strict:    Optional[bool]  = Query(None, description="swift_mt103 / pain001 / sepa_mandate: ISO 9362 test BICs only"),
    mask:      bool            = Query(False, description="Return regulation-compliant masked values (PCI DSS · GDPR · KVKK)"),
) -> dict:
    """Keyword arguments for ``jutsu.generate`` / ``jutsu.bulk``; absent parameters are left out."""
    given = {
        "locale": locale, "prefix": prefix, "network": network, "currency": currency,
        "carrier": carrier, "algorithm": algorithm, "gender": gender, "min": min, "max": max,
        "amount": amount, "words": words, "pattern": pattern, "dims": dims, "nnz": nnz,
        "secret": secret, "payload": payload, "format": format, "start": start, "end": end,
        "pair": pair, "description": description, "strict": strict, "mask": mask,
    }
    if pattern is not None and needs_matching(pattern):   # one request could block a worker for hours
        raise InvalidParameterError(
            "pattern: lookarounds, backreferences, flags, inner anchors and possessive or atomic groups "
            "are available in Python and on the command line only")
    unknown = sorted(set(request.query_params) - set(given) - _endpoint_params(request))
    if unknown:
        raise InvalidParameterError(
            f"Unknown query parameter {', '.join(map(repr, unknown))}. Supported: {', '.join(sorted(given))}"
        )
    return {k: v for k, v in given.items() if v is not None}


def _endpoint_params(request: Request) -> set:
    """Query parameters the endpoint declares itself (``count`` on /bulk)."""
    return {p.alias for p in request.scope["route"].dependant.query_params}
