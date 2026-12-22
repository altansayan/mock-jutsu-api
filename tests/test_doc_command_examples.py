"""The examples on the bulk/template/export/profile/company HOW-TO pages must run as printed."""
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate_full_docs import _COMMAND_EXAMPLES  # noqa: E402
from mockjutsu import jutsu  # noqa: E402
from mockjutsu.api.main import app  # noqa: E402

PY = [line for py, _ in _COMMAND_EXAMPLES.values() for line in py]
REST = [line for _, rest in _COMMAND_EXAMPLES.values() for line in rest]


@pytest.mark.parametrize("line", PY)
def test_python_example_runs(line):
    assert eval(line, {"jutsu": jutsu})


@pytest.mark.parametrize("line", REST)
def test_rest_example_runs(line):
    method, path, *body = line.split(" ", 2)
    r = TestClient(app).request(method, path, json=json.loads(body[0]) if body else None)
    assert r.status_code == 200, r.text
