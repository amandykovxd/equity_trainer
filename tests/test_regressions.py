"""Regression tests for bugs found while adding the pytest suite.

See CHANGELOG.md for the description of each fix.
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

import pytest

from core.lowball import deuce_to_seven, describe_deuce_to_seven
from tests.conftest import cards

ROOT = Path(__file__).resolve().parent.parent


def test_deuce_to_seven_suited_a5432_is_described_as_flush_not_straight_flush():
    # In 2-7 the ace is always high and A-2-3-4-5 is not a straight, so a
    # suited A-5-4-3-2 is an ace-high flush. The score was already right; the
    # text used to say "straight flush to the five".
    hand = cards("Ah5h4h3h2h")
    assert deuce_to_seven(hand)[0] == 5  # FLUSH
    text = describe_deuce_to_seven(hand)
    assert text.startswith("Флеш до туза"), text
    assert "Стрит-флеш" not in text


def test_poker_py_usage_examples_are_valid_card_sets():
    # The module docstring of poker.py used to show
    # "holdem equity AhKh --board Kh7h2c", which reuses the king of hearts and
    # is rejected by the program.
    from core.cards import parse_cards

    doc = ast.get_docstring(ast.parse((ROOT / "poker.py").read_text(encoding="utf-8")))
    examples = [line.split() for line in doc.splitlines()
                if " equity " in line and line.strip().startswith("python3")]
    assert examples
    for words in examples:
        all_cards = [w for w in words[4:] if not w.startswith("--") and re.match(r"^[2-9TJQKA]", w)]
        parsed = [card for chunk in all_cards for card in parse_cards(chunk)]
        assert len(parsed) == len(set(parsed)), words


def test_quiz_preflop_defined_once():
    # texas_holdem/drills.py contained two identical definitions of
    # quiz_preflop; the second silently shadowed the first.
    source = (ROOT / "texas_holdem" / "drills.py").read_text(encoding="utf-8")
    names = [node.name for node in ast.parse(source).body
             if isinstance(node, ast.FunctionDef)]
    assert names.count("quiz_preflop") == 1


@pytest.mark.parametrize(
    "args",
    [
        ["holdem", "equity", "9h8h", "--board", "Kh7h2c", "--vs", "KsQd"],
        ["o8", "equity", "As2d3h4c", "--board", "5h6c7s", "--vs", "KsKhQdJc"],
        ["27", "hand", "Ah5h4h3h2h"],
    ],
)
def test_cli_smoke(args):
    completed = subprocess.run(
        [sys.executable, str(ROOT / "poker.py"), *args],
        capture_output=True, text=True, encoding="utf-8", timeout=120,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
