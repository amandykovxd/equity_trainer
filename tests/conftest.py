"""Shared helpers for the pytest suite.

The project is a flat layout (``core/`` plus one package per variant), so the
repository root is put on ``sys.path`` by ``pythonpath = ["."]`` in
``pyproject.toml``. Nothing here needs to be installed.
"""
from __future__ import annotations

import importlib

import pytest

from core.cards import parse_cards

ALL_KEYS = [
    "texas_holdem",
    "omaha",
    "omaha_hi_lo",
    "short_deck",
    "five_card_draw",
    "seven_card_stud",
    "razz",
    "deuce_to_seven",
    "badugi",
]


def variant(key: str):
    return importlib.import_module("%s.rules" % key).VARIANT


def cards(text: str):
    return parse_cards(text)


@pytest.fixture
def exact_everything(monkeypatch):
    """Lift the exact-enumeration cap so preflop hold'em is enumerated fully."""
    import core.equity

    monkeypatch.setattr(core.equity, "EXACT_LIMIT", 10**8)
