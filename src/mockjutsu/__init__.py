__version__ = "1.2.0"


def __getattr__(name):
    """``from mockjutsu import jutsu`` — loaded on first use, so importing the package stays cheap."""
    if name == "jutsu":
        from mockjutsu.core import jutsu
        return jutsu
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
