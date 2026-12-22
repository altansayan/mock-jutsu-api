"""1.2.0 rejects unsupported parameters; 14 requests of the published collection still sent them."""
import json
import pathlib

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = [ROOT / "postman" / "mock-jutsu.postman_collection.json",
         ROOT / ".postman" / "collections" / "mock-jutsu.postman_collection.json"]


def _requests(items):
    for item in items:
        if "item" in item:
            yield from _requests(item["item"])
        else:
            yield item["name"], item["request"]


def test_both_copies_are_identical():
    assert FILES[0].read_text(encoding="utf-8") == FILES[1].read_text(encoding="utf-8")


@pytest.mark.parametrize("mask", ["false", "true"])
def test_every_request_succeeds(mask):
    client = TestClient(app)
    requests = list(_requests(json.loads(FILES[0].read_text(encoding="utf-8"))["item"]))
    assert len(requests) > 400
    failed = {}
    for name, req in requests:
        path = req["url"]["raw"].replace("{{baseUrl}}", "").replace("{{mask}}", mask)
        body = json.loads(req["body"]["raw"]) if "body" in req else None
        r = client.request(req["method"], path, json=body)
        if r.status_code != 200:
            failed[name] = (r.status_code, r.text[:120])
    assert not failed
