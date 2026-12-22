"""
mock-jutsu — entry point of the Docker image (``granian api.main:app``).

The application itself lives in the package, so the image and ``mockjutsu start-api`` cannot differ.
"""
from mockjutsu.api.main import app

__all__ = ["app"]
