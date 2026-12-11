"""Equity engine: exact enumeration, Monte Carlo, and pot splitting.

Published reference values
--------------------------
Preflop hold'em all-in numbers below come from DeucesCracked, "Preflop poker
equity matchups: exact data" — every row was produced by enumerating all
1,712,304 boards:
https://www.deucescracked.com/blog/preflop-poker-equity-matchups-exact-data

    AhAs vs KdKc   81.06% / 18.55% / tie 0.38%
    AhAs vs KhKs   82.36% / 17.09% / tie 0.54%
    QhQs vs AdKd   53.59% / 46.02% / tie 0.39%
    AhAs vs 7d2c   87.24% / 12.40% / tie 0.36%

Those are win/lose/tie frequencies; equity = win + tie / 2. The often-quoted
"AA vs KK is about 82/18" figure is the same matchup, rounded.
"""
from __future__ import annotations

import pytest

from core.equity import (
    equity,
    exact_improve_chance,
    next_card_outs,
    pot_shares,
    required_equity,
    rule_of_2_and_4,
)
from tests.conftest import ALL_KEYS, cards, variant

# (hero, villain, hero win, villain win, tie) — DeucesCracked, see module doc.
PUBLISHED_PREFLOP = [
    ("AhAs", "KdKc", 0.8106, 0.1855, 0.0038),
    ("AhAs", "KhKs", 0.8236, 0.1709, 0.0054),
    ("QhQs", "AdKd", 0.5359, 0.4602, 0.0039),
    ("AhAs", "7d2c", 0.8724, 0.1240, 0.0036),
]


# --------------------------------------------------------------------------
# Exact enumeration
# --------------------------------------------------------------------------


@pytest.mark.slow
@pytest.mark.parametrize("hero, villain, win, lose, tie", PUBLISHED_PREFLOP[:2])
def test_exact_preflop_enumeration_matches_published(exact_everything, hero, villain,
                                                     win, lose, tie):
    """Full 1,712,304-board enumeration reproduces the published table."""
    result = equity(variant("texas_holdem"), [cards(hero), cards(villain)])
    assert result.exact
    assert result.samples == 1_712_304
    assert result.hero_win == pytest.approx(win, abs=5e-5)
    assert result.hero_tie == pytest.approx(tie, abs=5e-5)
    assert result.hero_lose == pytest.approx(lose, abs=5e-5)
    assert result.hero_equity + result.villain_equities[0] == pytest.approx(1.0)


def test_turn_flush_draw_is_exactly_nine_outs_over_44():
    # 9h8h vs KsQd on Kh7h2cAd: only the 9 remaining hearts win, nothing ties.
    holdem = variant("texas_holdem")
    result = equity(holdem, [cards("9h8h"), cards("KsQd")], cards("Kh7h2cAd"))
    assert result.exact
    assert result.samples == 44
    assert result.hero_equity == pytest.approx(9 / 44)
    assert result.hero_tie == 0.0


def test_flop_is_enumerated_exactly():
    holdem = variant("texas_holdem")
    result = equity(holdem, [cards("9h8h"), cards("KsQd")], cards("Kh7h2c"))
    assert result.exact
    assert result.samples == 990  # C(45, 2) turn+river combinations


def test_board_plays_is_a_chop():
    holdem = variant("texas_holdem")
    result = equity(holdem, [cards("2c3d"), cards("4h5s")], cards("AsKsQsJsTs"))
    assert result.hero_equity == pytest.approx(0.5)
    assert result.hero_tie == 1.0


def test_three_way_chop_on_royal_board():
    holdem = variant("texas_holdem")
    result = equity(holdem, [cards("2c3d"), cards("4h5c"), cards("6d7c")],
                    cards("AhKhQhJhTh"))
    assert result.hero_equity == pytest.approx(1 / 3)
    assert result.villain_equities == pytest.approx([1 / 3, 1 / 3])


def test_short_deck_flush_beats_full_house_in_equity():
    sd = variant("short_deck")
    # Hero: flush (hearts). Villain: full house (nines full of sevens).
    result = equity(sd, [cards("AhKh"), cards("9s9d")], cards("9h7h7d6hTh"))
    assert result.hero_equity == 1.0


@pytest.mark.parametrize(
    "key, hero, villain, expected",
    [
        ("seven_card_stud", "AsAhAdKsKh2c3c", "QsQhQdJsJh2d3d", 1.0),
        ("razz", "As2h3d4c5sKhKd", "Ac2c3c4d6cQhQd", 1.0),   # wheel vs 6-low
        ("deuce_to_seven", "7s5h4d3c2s", "8s7h6d4c2h", 1.0),
        ("badugi", "4s3h2dAc", "7s5h3d2c", 1.0),
        ("five_card_draw", "9s9h7c4h2s", "QsQd7d4d2c", 0.0),
    ],
)
def test_fully_known_hands_without_a_board(key, hero, villain, expected):
    result = equity(variant(key), [cards(hero), cards(villain)])
    assert result.exact and result.samples == 1
    assert result.hero_equity == expected


# --------------------------------------------------------------------------
# Hi-lo splitting
# --------------------------------------------------------------------------


def test_o8_split_high_and_low():
    o8 = variant("omaha_hi_lo")
    shares, had_low = pot_shares(o8, [cards("As2d9hTc"), cards("KsKhQdJc")],
                                 cards("3h4c7s9dKd"))
    assert had_low
    assert shares == pytest.approx([0.5, 0.5])


def test_o8_quartered():
    o8 = variant("omaha_hi_lo")
    # Both hold A-2 for the same 7-4-3-2-A low; hero's kings also win high.
    shares, had_low = pot_shares(
        o8, [cards("As2dKcKh"), cards("Ac2hQsQd")], cards("3h4c7sKdQh"))
    assert had_low
    assert shares == pytest.approx([0.75, 0.25])


def test_o8_no_low_means_high_scoops():
    o8 = variant("omaha_hi_lo")
    shares, had_low = pot_shares(
        o8, [cards("As2d9hTc"), cards("KsKhQdJc")], cards("KdQh9sJhTd"))
    assert not had_low
    # Hero's A-T + K-Q-J is broadway; villain's best is a king-high straight.
    # Nobody can make a low, so the high hand takes the whole pot.
    assert shares == [1.0, 0.0]


def test_o8_equity_breakdown_on_flop():
    o8 = variant("omaha_hi_lo")
    result = equity(o8, [cards("As2d3h4c"), cards("KsKhQdJc")], cards("5h6c7s"))
    assert result.exact
    # Hero already has a 7-6-5-2-A low (A-2 + 5-6-7) and villain holds no low
    # cards at all, so hero wins the whole low half on every runout.
    assert result.hero_low_share == 1.0
    assert result.no_low == 0.0
    assert result.hero_equity == pytest.approx(0.5 + 0.5 * result.hero_high_share)


# --------------------------------------------------------------------------
# Monte Carlo
# --------------------------------------------------------------------------


@pytest.mark.parametrize("hero, villain, win, _lose, tie", PUBLISHED_PREFLOP)
def test_monte_carlo_close_to_published(hero, villain, win, _lose, tie):
    # 25,000 deals: standard error is about 0.25 pp at these equities, so a
    # 1 pp tolerance is ~4 sigma. The seed makes the run reproducible anyway.
    result = equity(variant("texas_holdem"), [cards(hero), cards(villain)], seed=2024)
    assert not result.exact
    assert result.samples == 25_000
    assert result.hero_equity == pytest.approx(win + tie / 2, abs=0.01)


def test_monte_carlo_is_reproducible_with_seed():
    holdem = variant("texas_holdem")
    first = equity(holdem, [cards("AhKh"), []], iterations=2000, seed=7)
    second = equity(holdem, [cards("AhKh"), []], iterations=2000, seed=7)
    assert first == second


def test_monte_carlo_small_run_agrees_with_large_run():
    # Villain has two known cards; the engine samples the other two.
    # Compare with a much larger seeded run rather than a hand-picked number.
    omaha = variant("omaha")
    players = [cards("AsAhKsKh"), cards("9s8d")]
    small = equity(omaha, players, cards("Qh7h2d"), iterations=1500, seed=1)
    large = equity(omaha, players, cards("Qh7h2d"), iterations=12000, seed=2)
    # SE of the small run is ~1.3 pp, so 4 pp is about 3 sigma.
    assert abs(small.hero_equity - large.hero_equity) < 0.04


@pytest.mark.parametrize("key", ALL_KEYS)
def test_equities_sum_to_one(key):
    game = variant(key)
    result = equity(game, [[], [], []], iterations=300, seed=11)
    assert result.hero_equity + sum(result.villain_equities) == pytest.approx(1.0)


# --------------------------------------------------------------------------
# Outs, odds and validation
# --------------------------------------------------------------------------


def test_outs_flush_draw_and_open_ender():
    holdem = variant("texas_holdem")
    outs, _ = next_card_outs(holdem, cards("9h8h"), cards("KsQd"), cards("Kh7h2c"))
    assert len(outs) == 9 and all(card.suit == "h" for card in outs)
    outs, _ = next_card_outs(holdem, cards("9s8d"), cards("AhAc"), cards("7hTc2s"))
    assert sorted({card.rank for card in outs}) == [6, 11] and len(outs) == 8


def test_odds_math():
    assert required_equity(100, 50) == pytest.approx(1 / 3)
    assert required_equity(100, 100) == pytest.approx(0.5)
    assert rule_of_2_and_4(9, 2) == pytest.approx(0.36)
    assert rule_of_2_and_4(9, 1) == pytest.approx(0.18)
    # 1 - (38/47)(37/46) and 9/46.
    assert exact_improve_chance(9, 47, 2) == pytest.approx(1 - 38 / 47 * 37 / 46)
    assert exact_improve_chance(9, 46, 1) == pytest.approx(9 / 46)
    with pytest.raises(ValueError):
        required_equity(100, 0)


@pytest.mark.parametrize(
    "key, players, board",
    [
        ("texas_holdem", ["AhKh"], ""),               # one player
        ("texas_holdem", ["AhKhQh", "2c2d"], ""),     # too many hole cards
        ("texas_holdem", ["AhKh", "AhQd"], ""),       # duplicate card
        ("texas_holdem", ["AhKh", "2c2d"], "3c4c5c6c7c8c"),  # board too big
        ("short_deck", ["AhKh", "2c2d"], ""),         # card not in a 36-card deck
    ],
)
def test_invalid_input_is_rejected(key, players, board):
    with pytest.raises(ValueError):
        equity(variant(key), [cards(p) for p in players], cards(board))
