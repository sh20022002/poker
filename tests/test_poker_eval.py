import random

import pytest

from poker_eval import best_7card_rank, hero_win_probability

category = lambda cards: best_7card_rank(cards) // 100_000_000


@pytest.mark.parametrize("cards, expected", [
    (["As", "Ks", "Qs", "Js", "Ts", "2d", "3c"], 9),  # straight flush
    (["2c", "3c", "4c", "5c", "6c", "Kd", "As"], 9),  # straight flush, unsorted input
    (["Kd", "2c", "As", "9c", "5c", "Jc", "3c"], 6),  # flush, unsorted input
    (["As", "Ad", "Ah", "Ac", "2s", "3d", "4c"], 8),  # four of a kind
    (["As", "Ad", "Ah", "Ks", "Kd", "2c", "3h"], 7),  # full house
    (["As", "Ad", "Ah", "Ks", "Kd", "Kh", "2c"], 7),  # two trips = full house
    (["2s", "5s", "9s", "Js", "Ks", "Ad", "3c"], 6),  # flush
    (["As", "2d", "3h", "4c", "5s", "9d", "Jc"], 5),  # wheel straight
    (["7s", "7d", "7h", "2c", "9s", "Jd", "Kc"], 4),  # three of a kind
    (["7s", "7d", "9h", "9c", "2s", "Jd", "Kc"], 3),  # two pair
    (["7s", "7d", "2h", "4c", "9s", "Jd", "Kc"], 2),  # pair
    (["As", "Kd", "9h", "7c", "5s", "3d", "2c"], 1),  # high card
])
def test_categories(cards, expected):
    assert category(cards) == expected


def test_high_card_never_beats_a_better_category():
    ace_high = best_7card_rank(["As", "Kd", "Qh", "Jc", "9s", "3d", "2c"])
    low_pair = best_7card_rank(["2s", "2d", "4h", "6c", "8s", "9d", "Jc"])
    assert ace_high < low_pair


def test_kickers_break_ties():
    assert best_7card_rank(["As", "Kd", "9h", "7c", "5s", "3d", "2c"]) > \
           best_7card_rank(["As", "Qd", "9h", "7c", "5s", "3d", "2c"])


def test_known_equities():
    random.seed(1)
    assert hero_win_probability(["As", "Ah"], [], 1, sims=20000) == pytest.approx(0.85, abs=0.015)
    assert hero_win_probability(["7s", "2h"], [], 1, sims=20000) == pytest.approx(0.35, abs=0.015)


def test_complete_board_is_deterministic():
    board = ["Ah", "Ad", "Ac", "Kd", "2s"]
    assert hero_win_probability(["As", "Kh"], board, 3, sims=300) == 1.0


def test_flush_kickers_use_the_flush_suit():
    # Clubs: A 9 5 3 2. The off-suit K and Q must not be counted as flush cards.
    a = best_7card_rank(["Kd", "2c", "Ac", "9c", "5c", "Qh", "3c"])
    b = best_7card_rank(["Kd", "2c", "Ac", "Tc", "5c", "Qh", "3c"])
    assert a // 100_000_000 == b // 100_000_000 == 6
    assert b > a  # A T vs A 9 decides it
