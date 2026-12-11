"""Hand rankings for every variant, including lowball and hi-lo rules.

Rules referenced: Robert's Rules of Poker (TDA-style house rules) for
Omaha "exactly two", 8-or-better qualifier, A-5 and 2-7 lowball, and
badugi; Triton / "Six Plus" rules for short deck (flush > full house,
trips > straight, A-6-7-8-9 is the lowest straight).
"""
from __future__ import annotations

import random
from collections import Counter
from itertools import combinations

import pytest

from core.cards import full_deck, short_deck
from core.evaluator import FLUSH, HIGH_CARD, STRAIGHT, STRAIGHT_FLUSH
from core.lowball import (
    ace_to_five,
    badugi,
    deuce_to_seven,
    eight_or_better,
)
from tests.conftest import ALL_KEYS, cards, variant

# --------------------------------------------------------------------------
# Omaha: exactly two hole cards and exactly three board cards
# --------------------------------------------------------------------------


def test_omaha_single_suited_hole_card_makes_no_flush():
    omaha = variant("omaha")
    # Four hearts on board, only one heart in hand: no flush in Omaha.
    score = omaha.evaluate_high(cards("Ah2s3d4c"), cards("Kh7h2h9hTc"))
    assert score[0] != FLUSH
    # The same cards in hold'em (any 5 of 7) are a flush.
    holdem = variant("texas_holdem")
    assert holdem.evaluate_high(cards("Ah2s"), cards("Kh7h2h9hTc"))[0] == FLUSH


def test_omaha_four_card_straight_in_hand_does_not_play():
    omaha = variant("omaha")
    score = omaha.evaluate_high(cards("AsKsQsJs"), cards("Ts2d3c"))
    assert score[0] != STRAIGHT_FLUSH and score[0] != STRAIGHT


def test_omaha_board_quads_do_not_play_as_quads():
    omaha = variant("omaha")
    # Only three board cards can be used, so four aces on board are trips.
    score = omaha.evaluate_high(cards("KsKh2c3d"), cards("AsAhAdAc7h"))
    assert score[0] == 6  # full house AAA-KK, not quads


# --------------------------------------------------------------------------
# Omaha hi-lo (8 or better)
# --------------------------------------------------------------------------


def test_o8_low_uses_exactly_two_hole_cards():
    o8 = variant("omaha_hi_lo")
    assert o8.evaluate_low(cards("As2d9hTc"), cards("3h4c7s9dQh")) == (7, 4, 3, 2, 1)
    # One low card in hand is not enough, even with four low cards on board.
    assert o8.evaluate_low(cards("AsKhQdJc"), cards("2h3c4d5sKd")) is None


def test_o8_low_needs_three_distinct_low_board_cards():
    o8 = variant("omaha_hi_lo")
    assert o8.evaluate_low(cards("As2d9hTc"), cards("KdQh9sJhTd")) is None
    assert o8.evaluate_low(cards("As2d9hTc"), cards("3h3c9sJh7d")) is None


def test_o8_counterfeited_low():
    o8 = variant("omaha_hi_lo")
    board = cards("2c4d5sKdQh")
    # A-2 in hand, but the deuce on board pairs ours: the only low board cards
    # are 2-4-5, so A-2 + three distinct board cards is impossible -> no low.
    assert o8.evaluate_low(cards("As2dKhKc"), board) is None
    # A-3 uses the same board for the nut low, the wheel 5-4-3-2-A.
    assert o8.evaluate_low(cards("Ac3hJsJd"), board) == (5, 4, 3, 2, 1)


@pytest.mark.parametrize("seed", [3, 4, 5])
def test_o8_fast_low_matches_card_by_card_search(seed):
    from omaha_hi_lo.rules import best_low, evaluate_low

    rng = random.Random(seed)
    for _ in range(500):
        deck = full_deck()
        rng.shuffle(deck)
        hole, board = deck[:4], deck[4:9]
        slow = best_low(hole, board)
        assert evaluate_low(hole, board) == (None if slow is None else slow[0])


def test_eight_or_better_qualifier():
    assert eight_or_better(cards("5s4h3d2cAs")) == (5, 4, 3, 2, 1)
    assert eight_or_better(cards("8s7h6d5c4s")) == (8, 7, 6, 5, 4)
    assert eight_or_better(cards("9s8h7d6c5s")) is None
    assert eight_or_better(cards("8s8h7d6c5s")) is None


# --------------------------------------------------------------------------
# Short deck
# --------------------------------------------------------------------------

SHORT_DECK_LADDER = [
    "Ah6h7h8h9h",   # straight flush (A-6-7-8-9 suited)
    "7h7d7s7cKh",   # quads
    "AhKh9h7h6h",   # flush  (beats full house in short deck)
    "AsAhAdKsKh",   # full house
    "9s9d9c7h6s",   # trips  (beats straight in short deck)
    "6s7d8h9cTs",   # straight
    "AsAhKdKc7h",   # two pair
    "AsAhKdQc7h",   # pair
    "AsKdQh9c7s",   # high card
]


def test_short_deck_ladder():
    sd = variant("short_deck")
    scores = [sd.evaluate_high(cards(text), ()) for text in SHORT_DECK_LADDER]
    assert scores == sorted(scores, reverse=True)
    assert len(set(score[0] for score in scores)) == len(scores)


def test_short_deck_ace_plays_low_only_below_six():
    from short_deck.rules import SD_STRAIGHT, evaluate

    assert evaluate(cards("As6d7h8c9s")) == (SD_STRAIGHT, 9)
    assert evaluate(cards("6s7d8h9cTs")) > evaluate(cards("As6d7h8c9s"))


def _short_deck_reference(hand):
    ladder = ["hc", "pair", "2p", "straight", "trips", "fh", "flush", "quads", "sf"]
    best = None
    for five in combinations(hand, 5):
        ranks = sorted((card.rank for card in five), reverse=True)
        is_flush = len({card.suit for card in five}) == 1
        straight = 0
        if len(set(ranks)) == 5:
            if ranks[0] - ranks[4] == 4:
                straight = ranks[0]
            elif ranks == [14, 9, 8, 7, 6]:
                straight = 9
        counts = Counter(ranks)
        groups = sorted(counts.items(), key=lambda item: (-item[1], -item[0]))
        shape = tuple(count for _rank, count in groups)
        by_group = tuple(rank for rank, _count in groups)
        if straight and is_flush:
            score = (ladder.index("sf"), straight)
        elif shape == (4, 1):
            score = (ladder.index("quads"),) + by_group
        elif is_flush:
            score = (ladder.index("flush"),) + tuple(ranks)
        elif shape == (3, 2):
            score = (ladder.index("fh"),) + by_group
        elif shape == (3, 1, 1):
            score = (ladder.index("trips"),) + by_group
        elif straight:
            score = (ladder.index("straight"), straight)
        elif shape == (2, 2, 1):
            score = (ladder.index("2p"),) + by_group
        elif shape == (2, 1, 1, 1):
            score = (ladder.index("pair"),) + by_group
        else:
            score = (ladder.index("hc"),) + tuple(ranks)
        best = score if best is None or score > best else best
    return best


def test_short_deck_matches_brute_force_reference():
    from short_deck.rules import evaluate

    rng = random.Random(36)
    for _ in range(3000):
        deck = short_deck()
        rng.shuffle(deck)
        hand = deck[: rng.choice([5, 6, 7])]
        assert evaluate(hand) == _short_deck_reference(hand)


# --------------------------------------------------------------------------
# A-5 lowball (razz)
# --------------------------------------------------------------------------


def test_razz_wheel_is_the_nuts():
    wheel = ace_to_five(cards("5s4h3d2cAs"))
    assert wheel < ace_to_five(cards("6s4h3d2cAs"))
    # Straights and flushes do not count against an A-5 low.
    assert ace_to_five(cards("5s4s3s2sAs")) == wheel


def test_razz_ordering():
    assert ace_to_five(cards("8s6h5d3cAs")) < ace_to_five(cards("8s7h2d3cAs"))
    assert ace_to_five(cards("Ks9h7d4c2s")) < ace_to_five(cards("AsAh5d4c3s"))
    # Lower pair is better than higher pair.
    assert ace_to_five(cards("2s2h7d5c3s")) < ace_to_five(cards("3s3h7d5c2s"))


def test_razz_best_five_of_seven():
    razz = variant("razz")
    # Pair of aces is ignored by picking five distinct ranks.
    assert razz.evaluate_low(cards("AsAh2d3c4s7h Kd"), ()) == (0, 7, 4, 3, 2, 1)


# --------------------------------------------------------------------------
# 2-7 lowball
# --------------------------------------------------------------------------


def test_deuce_to_seven_nuts_and_traps():
    best = deuce_to_seven(cards("7s5h4d3c2s"))
    assert best < deuce_to_seven(cards("7s6h4d3c2s"))
    assert best < deuce_to_seven(cards("6s5h4d3c2s"))   # straight
    assert best < deuce_to_seven(cards("7s5s4s3s2s"))   # flush
    assert deuce_to_seven(cards("6s5h4d3c2s"))[0] == STRAIGHT


def test_deuce_to_seven_ace_is_high_and_no_wheel():
    a5432 = deuce_to_seven(cards("As5h4d3c2s"))
    assert a5432 == (HIGH_CARD, 14, 5, 4, 3, 2)
    # Ace-high is worse than any king-high no-pair hand.
    assert deuce_to_seven(cards("KsQhJd9c8s")) < a5432
    # A-K-Q-J-T is a straight in 2-7.
    assert deuce_to_seven(cards("AsKhQdJcTs"))[0] == STRAIGHT


# --------------------------------------------------------------------------
# Badugi
# --------------------------------------------------------------------------


def test_badugi_rankings():
    nuts = badugi(cards("4s3h2dAc"))
    assert nuts == (0, 4, 3, 2, 1)
    assert nuts < badugi(cards("7s5h3d2c"))
    # Any four-card badugi beats any three-card hand.
    assert badugi(cards("KsQhJdTc")) < badugi(cards("3s2hAd2c"))
    # A pair or a repeated suit drops the hand to three cards.
    assert badugi(cards("4s3h2d2c"))[0] == 1
    assert badugi(cards("4s3h2dAs"))[0] == 1
    assert badugi(cards("4s4h4d4c")) == (3, 4)
    # Among three-card hands the lowest high card wins.
    assert badugi(cards("3s2hAd2d")) < badugi(cards("4s3h2d2c"))


# --------------------------------------------------------------------------
# Stud and draw reuse the standard high-hand evaluator
# --------------------------------------------------------------------------


@pytest.mark.parametrize("key", ["seven_card_stud", "five_card_draw"])
def test_stud_and_draw_use_hole_cards_only(key):
    game = variant(key)
    assert game.board_size == 0
    hand = cards("AsKsQsJsTs") if game.hole_size == 5 else cards("AsKsQsJsTs2h3d")
    assert game.evaluate_high(hand, ()) == (STRAIGHT_FLUSH, 14)


@pytest.mark.parametrize("key", ALL_KEYS)
def test_variant_metadata_is_consistent(key):
    game = variant(key)
    deck = game.deck()
    assert len(deck) == len(set(deck))
    if game.mode in ("high", "split"):
        assert game.evaluate_high is not None
    if game.mode in ("low", "split"):
        assert game.evaluate_low is not None
