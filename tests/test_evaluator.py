"""High-hand evaluator (hold'em, stud, five-card draw, Omaha building block).

Besides hand-picked cases, ``test_matches_brute_force_reference`` compares
``core.evaluator.evaluate`` with a deliberately naive, independent reference
implementation (classify every 5-card subset, take the max) on thousands of
seeded random hands.
"""
from __future__ import annotations

import random
from collections import Counter
from itertools import combinations

import pytest

from core.cards import full_deck
from core.evaluator import (
    FLUSH,
    FOUR_OF_A_KIND,
    FULL_HOUSE,
    HIGH_CARD,
    ONE_PAIR,
    STRAIGHT,
    STRAIGHT_FLUSH,
    THREE_OF_A_KIND,
    TWO_PAIR,
    compare,
    evaluate,
)
from tests.conftest import cards

# One hand per category, strongest first (standard poker hand ranking).
LADDER = [
    ("AsKsQsJsTs", STRAIGHT_FLUSH),
    ("7h7d7s7cKh", FOUR_OF_A_KIND),
    ("AhAdAcKsKh", FULL_HOUSE),
    ("Ah9h7h4h2h", FLUSH),
    ("9s8d7h6c5s", STRAIGHT),
    ("QhQdQc8s3h", THREE_OF_A_KIND),
    ("AsAhKdKc7h", TWO_PAIR),
    ("AsAhKdQc7h", ONE_PAIR),
    ("AsKdQh9c4s", HIGH_CARD),
]


@pytest.mark.parametrize("text, category", LADDER)
def test_category_detection(text, category):
    assert evaluate(cards(text))[0] == category


def test_category_ladder_is_strictly_decreasing():
    for (stronger, _), (weaker, _) in zip(LADDER, LADDER[1:]):
        assert compare(cards(stronger), cards(weaker)) == 1


@pytest.mark.parametrize(
    "better, worse",
    [
        ("AsAhKdQc7h", "AsAhKdJc7h"),   # pair: second kicker decides
        ("AsAhKdQc8h", "AdAcKsQh7d"),   # pair: last kicker decides
        ("AsKsQsJs9s", "KdQdJdTd8d"),   # flush: high card
        ("AdKdQd3d2d", "AsKs9s8s2s"),   # flush: second card decides
        ("AhAdAcKsKh", "KdKcKhAsAd"),   # full house: trips rank first
        ("2s2h2d3c3h", "AsAhKdKc7h"),   # any full house beats two pair
        ("KsKhQdQc2h", "KdKcJdJsAh"),   # two pair: second pair decides
        ("7s7h7d7c2h", "6s6h6d6cAh"),   # quads: quad rank before kicker
        ("6s5d4c3s2h", "Ah5d4c3s2h"),   # 6-high straight beats the wheel
    ],
)
def test_tiebreakers(better, worse):
    assert compare(cards(better), cards(worse)) == 1


def test_identical_strength_is_a_tie():
    assert compare(cards("AsAhKdQc7h"), cards("AcAdKsQh7d")) == 0


def test_wheel_is_five_high_straight():
    assert evaluate(cards("Ah5d4c3s2h")) == (STRAIGHT, 5)
    assert evaluate(cards("Ah5h4h3h2h")) == (STRAIGHT_FLUSH, 5)
    assert evaluate(cards("Ah5d4c3s2h"), wheel=False)[0] == HIGH_CARD


def test_no_wraparound_straight():
    # Q-K-A-2-3 is not a straight in any standard poker variant.
    assert evaluate(cards("QhKdAc2s3h"))[0] == HIGH_CARD


def test_best_five_of_seven():
    assert evaluate(cards("Ah2c AsAd3h4s5c"))[0] == STRAIGHT
    assert evaluate(cards("AhKh QhJhTh3d4s")) == (STRAIGHT_FLUSH, 14)
    assert evaluate(cards("AhKh QhJh2h3d4s"))[0] == FLUSH
    # Two sets of trips in seven cards make a full house (AAA-KK).
    assert evaluate(cards("AhAd AsKhKd2c3s")) == (FULL_HOUSE, 14, 13)
    # Three pairs: the best two count and the third pair's rank can kick.
    assert evaluate(cards("AhAd KsKh QdQc2s")) == (TWO_PAIR, 14, 13, 12)


# --------------------------------------------------------------------------
# Independent brute-force reference
# --------------------------------------------------------------------------

_REF_LADDER = ["hc", "pair", "2p", "trips", "straight", "flush", "fh", "quads", "sf"]


def _reference_five(five):
    ranks = sorted((card.rank for card in five), reverse=True)
    is_flush = len({card.suit for card in five}) == 1
    straight = 0
    if len(set(ranks)) == 5:
        if ranks[0] - ranks[4] == 4:
            straight = ranks[0]
        elif ranks == [14, 5, 4, 3, 2]:
            straight = 5
    counts = Counter(ranks)
    groups = sorted(counts.items(), key=lambda item: (-item[1], -item[0]))
    shape = tuple(count for _rank, count in groups)
    by_group = tuple(rank for rank, _count in groups)
    if straight and is_flush:
        return (_REF_LADDER.index("sf"), straight)
    if shape == (4, 1):
        return (_REF_LADDER.index("quads"),) + by_group
    if shape == (3, 2):
        return (_REF_LADDER.index("fh"),) + by_group
    if is_flush:
        return (_REF_LADDER.index("flush"),) + tuple(ranks)
    if straight:
        return (_REF_LADDER.index("straight"), straight)
    name = {(3, 1, 1): "trips", (2, 2, 1): "2p", (2, 1, 1, 1): "pair"}.get(shape, "hc")
    return (_REF_LADDER.index(name),) + (by_group if name != "hc" else tuple(ranks))


def _reference(hand):
    return max(_reference_five(five) for five in combinations(hand, 5))


@pytest.mark.parametrize("size", [5, 6, 7])
def test_matches_brute_force_reference(size):
    rng = random.Random(1000 + size)
    for _ in range(3000):
        deck = full_deck()
        rng.shuffle(deck)
        hand = deck[:size]
        assert evaluate(hand) == _reference(hand), [str(card) for card in hand]
