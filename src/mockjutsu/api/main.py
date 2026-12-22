"""
mock-jutsu — FastAPI application, served by ``mockjutsu start-api`` and by the Docker image.
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)

The API has no authentication and no rate limit: put it behind a gateway before exposing it.
"""

from typing import Any, Dict, List, Literal, Optional

from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from mockjutsu import __version__
from mockjutsu.api.params import generator_params
from mockjutsu.cli import _REFERENCE
from mockjutsu.core import ALL_TYPES, jutsu
from mockjutsu.errors import MockJutsuError, UnknownDataTypeError

MAX_COUNT = 1000
MAX_FIELDS = 100

app = FastAPI(
    title="mock-jutsu API",
    description=f"Algorithmic Mock Data Engine — {len(ALL_TYPES)} Types, 6 Locales",
    version=__version__,
    contact={"name": "Altan Sezer Ayan - A.S.A", "url": "https://github.com/altansayan"},
)


# ── Request bodies ────────────────────────────────────────────────────────────

class RecordRequest(BaseModel):
    """Fields of a record: ``schema`` maps field names to types, ``types`` uses the type as the name."""
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    types: Optional[List[str]] = Field(None, min_length=1, max_length=MAX_FIELDS)
    schema_map: Optional[Dict[str, str]] = Field(None, alias="schema", min_length=1, max_length=MAX_FIELDS)
    count: int = Field(1, ge=1, le=MAX_COUNT)
    locale: str = "TR"

    @model_validator(mode="after")
    def _one_source(self):
        if (self.types is None) == (self.schema_map is None):
            raise ValueError("provide either 'types' (list) or 'schema' (field name → type)")
        return self

    @property
    def fields(self) -> Dict[str, str]:
        return self.schema_map or {t: t for t in self.types}


class ExportRequest(RecordRequest):
    count: int = Field(10, ge=1, le=MAX_COUNT)
    format: Literal["json", "csv", "sql"] = "json"
    table: str = "records"
    excel_safe: bool = False


# ── Info ──────────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "service": "mock-jutsu API",
        "version": __version__,
        "developer": "Altan Sezer Ayan - A.S.A",
        "github": "https://github.com/altansayan",
        "endpoints": [
            "GET  /generate/{type}",
            "GET  /bulk/{type}",
            "POST /template",
            "GET  /profile",
            "GET  /company",
            "POST /export",
            "GET  /list",
            "GET  /health",
        ],
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/list")
def list_types(cat: str = ""):
    rows = [
        {
            "type": r[0].strip(),
            "category": r[1],
            "locale_aware": r[2],
            "example": r[3],
            "description": r[5] if len(r) > 5 else "",
        }
        for r in _REFERENCE
        if r[0].strip() and not r[0].strip().startswith("--")
        and (not cat or cat.lower() in r[1].lower())
    ]
    return {"count": len(rows), "types": rows}


# ── Generation ────────────────────────────────────────────────────────────────

@app.get("/generate/{data_type}")
def generate(data_type: str, params: Dict[str, Any] = Depends(generator_params)):
    """One value. Unknown parameters are rejected with HTTP 422, unknown types with 404."""
    return {
        "type":   data_type,
        "locale": params.get("locale", "TR"),
        "result": jutsu.generate(data_type, **params),
        "masked": params["mask"],
        "status": "success",
    }


@app.get("/bulk/{data_type}")
def bulk(
    data_type: str,
    count: int = Query(10, ge=1, le=MAX_COUNT),
    params: Dict[str, Any] = Depends(generator_params),
):
    """Accepts the same parameters as /generate."""
    return {
        "type": data_type,
        "locale": params.get("locale", "TR"),
        "count": count,
        "masked": params["mask"],
        "results": jutsu.bulk(data_type, count=count, **params),
    }


@app.post("/template")
def template(req: RecordRequest):
    """Records as ``{"types": ["uuid", "iban"]}`` or ``{"schema": {"id": "uuid", "mobile": "phone"}}``."""
    records = jutsu.template(req.fields, count=req.count, locale=req.locale)
    return {
        "types": list(req.fields.values()),
        "locale": req.locale,
        "count": req.count,
        "result": records[0] if req.count == 1 else records,
    }


def _entities(make, locale: str, count: int) -> dict:
    results = [make(locale=locale) for _ in range(count)]
    return {"locale": locale, "count": count, "result": results[0] if count == 1 else results}


@app.get("/profile")
def profile(
    locale: str = Query("TR", description="TR UK US DE FR RU"),
    count: int = Query(1, ge=1, le=100),
):
    return _entities(jutsu.profile, locale, count)


@app.get("/company")
def company(
    locale: str = Query("TR", description="TR UK US DE FR RU"),
    count: int = Query(1, ge=1, le=100),
):
    return _entities(jutsu.company, locale, count)


@app.post("/export")
def export(req: ExportRequest):
    """Same body as /template plus ``format`` (json · csv · sql), ``table`` and ``excel_safe``."""
    return {
        "locale": req.locale,
        "count": req.count,
        "format": req.format,
        "result": jutsu.export(req.fields, count=req.count, format=req.format, locale=req.locale,
                               table=req.table, excel_safe=req.excel_safe),
    }


# ── Error handling ────────────────────────────────────────────────────────────

@app.exception_handler(MockJutsuError)
async def _mockjutsu_error(_request: Request, exc: MockJutsuError):
    """Invalid input → 4xx with a clear message (never HTTP 200 with an 'ERROR' string)."""
    status = 404 if isinstance(exc, UnknownDataTypeError) else 422
    return JSONResponse(status_code=status, content={"status": "error", "error": str(exc)})


@app.exception_handler(RequestValidationError)
async def _validation_error(_request: Request, exc: RequestValidationError):
    """Same body shape as every other error."""
    parts = [f"{'.'.join(str(p) for p in e['loc'][1:]) or 'body'}: {e['msg']}" for e in exc.errors()]
    return JSONResponse(status_code=422, content={"status": "error", "error": "; ".join(parts)})
