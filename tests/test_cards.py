import pytest

from core.cards import BadCard, Card, check_no_duplicates, full_deck, plain, short_deck
from tests.conftest import cards


def test_full_deck_has_52_unique_cards():
    deck = full_deck()
    assert len(deck) == 52
    assert len(set(deck)) == 52


def test_short_deck_is_36_cards_six_and_up():
    deck = short_deck()
    assert len(deck) == 36
    assert min(card.rank for card in deck) == 6


@pytest.mark.parametrize(
    "text, expected",
    [
        ("AhKh", "AhKh"),
        ("As Kh", "AsKh"),
        ("As, Kh, 10d", "AsKhTd"),
        ("ah th", "AhTh"),          # lower-case ranks are accepted
        ("A♠ K♥", "AsKh"),          # suit symbols are accepted
        ("", ""),
    ],
)
def test_parse_cards_accepts_common_notations(text, expected):
    assert plain(cards(text)) == expected


@pytest.mark.parametrize("text", ["AhAh", "Zx", "Ah5", "A", "1s"])
def test_parse_cards_rejects_bad_input(text):
    with pytest.raises(BadCard):
        cards(text)


def test_check_no_duplicates_across_groups():
    with pytest.raises(BadCard):
        check_no_duplicates(cards("AhKh"), cards("Ah2c"))
    check_no_duplicates(cards("AhKh"), cards("AsKs"))


def test_card_str_roundtrip():
    assert str(Card(10, "h")) == "Th"
    assert str(Card(14, "s")) == "As"
