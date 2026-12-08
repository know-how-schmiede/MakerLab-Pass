"""Shared reader errors for both direct script and package entry points."""


class ReaderError(ValueError):
    """An actionable reader error without raw card data or provider messages."""
