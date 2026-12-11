# equity_trainer

[![CI](https://github.com/amandykovxd/equity_trainer/actions/workflows/ci.yml/badge.svg)](https://github.com/amandykovxd/equity_trainer/actions/workflows/ci.yml)

A terminal poker equity calculator and study trainer for nine poker variants,
written in pure Python with no dependencies. It calculates equity, counts outs,
checks pot odds, and comes with lessons, quizzes and a glossary of over 150 terms
([GLOSSARY.md](GLOSSARY.md)).

**The interface, lessons and glossary are in Russian.** This README, the
code layout and the tests are the English entry point.

It is a study tool for use between sessions. It does not connect to any poker
site or read the screen.

## Supported variants

| Folder | CLI aliases | Hole cards | Board | Deck | Winner | Hand ranking |
|---|---|---|---|---|---|---|
| [`texas_holdem`](texas_holdem/) | `holdem`, `nlhe` | 2 | 5 | 52 | high | best 5 of 7 |
| [`omaha`](omaha/) | `plo` | 4 | 5 | 52 | high | exactly 2 hole + 3 board |
| [`omaha_hi_lo`](omaha_hi_lo/) | `o8`, `hilo` | 4 | 5 | 52 | split | high + A-5 low, 8-or-better, exactly 2 + 3 for each half |
| [`short_deck`](short_deck/) | `shortdeck`, `6plus` | 2 | 5 | 36 (6–A) | high | flush > full house, trips > straight, A-6-7-8-9 is the lowest straight |
| [`five_card_draw`](five_card_draw/) | `draw` | 5 | – | 52 | high | standard |
| [`seven_card_stud`](seven_card_stud/) | `stud` | 7 | – | 52 | high | best 5 of 7 |
| [`razz`](razz/) | `razz` | 7 | – | 52 | low | A-5 lowball: straights and flushes ignored, 5-4-3-2-A is the nuts |
| [`deuce_to_seven`](deuce_to_seven/) | `27`, `2-7`, `triple` | 5 | – | 52 | low | 2-7 lowball: ace high, straights and flushes count against you, 7-5-4-3-2 is the nuts |
| [`badugi`](badugi/) | `badugi` | 4 | – | 52 | low | largest set of distinct ranks *and* suits, then lowest; A-2-3-4 rainbow is the nuts |

Each folder has its own `rules.py` (a `Variant` description), `lessons.py`,
`equity_calculator.py` (a standalone entry point) and a README in Russian.

## Quick start

Requires Python 3.10 or newer. There is nothing to install:

```sh
python3 poker.py                 # menu with all variants
python3 poker.py list            # variant overview
python3 poker.py holdem equity 9h8h --board Kh7h2c --vs KsQd --pot 100 --bet 50
python3 poker.py test            # built-in self-test (same as python3 selftest.py)
```

You can also run `pip install .` to get a `poker` command.

Write cards as rank + suit: `As` (ace of spades), `Th` or `10h`, `7d`, `2c`.
Separate opponents with `/`, e.g. `--vs KsQd/7c7d`. Leave out `--vs` to play
against random hands (`--opponents N`). Opponents' hands can be partly known;
the engine deals the missing cards at random.

### Example: hold'em flush draw on the flop

Output below was captured from a real run (colours stripped):

```text
$ python3 poker.py holdem equity 9h8h --board Kh7h2c --vs KsQd --pot 100 --bet 50

Ситуация
----------
  Улица:      флоп
  Борд:       K♥ 7♥ 2♣
  Ваши карты: 9♥ 8♥
  Соперник 1: K♠ Q♦

  Сейчас у вас: Старшая карта — король
  У соперника:  Пара королей

Equity
--------
  ████████████░░░░░░░░░░░░░░░░░░  39.8%

Ваша equity: 39.8%   (точный перебор)
  весь банк: 39.8%   часть банка: 0.0%   ничего: 60.2%
  соперник 1: 60.2%

Аутсы
-------
  Аутсов: 9 — A♥ Q♥ J♥ T♥ 6♥ 5♥ 4♥ 3♥ 2♥
  Это карты, которые приходят на борд и выводят вас вперёд.

  Правило 4: 9 × 4 = 36%
  Точная вероятность попасть: 36.4%

Решение по пот-оддсам
-----------------------
  В банке 100, ставка соперника 50.
  Требуемая equity: 33.3%   (50 / 150)
  Ваша equity:      39.8%
  Ожидание колла:   +9.7

  ✓ Колл выгоден (+6.5 п.п. equity сверх требуемой).

  → Это расчёт только для колла. Рейз может быть выгоден и там, где колл
    убыточен — но это следующая ступень обучения.
```

In English: the equity is 39.8%, computed by exact enumeration ("точный
перебор") of all 990 turn and river cards. There are 9 outs. The rule of 4
estimates 36% and the exact chance of hitting is 36.4%. Calling 50 into 100
needs 33.3% equity, so the call is profitable, with an expected value of +9.7.

### Example: Omaha hi-lo split pot

```text
$ python3 poker.py o8 equity As2d3h4c --board 5h6c7s --vs KsKhQdJc

  Сейчас у вас: Хай: Стрит до семёрки   |   Лоу 7-6-5-2-A — играют A♠ 2♦ 5♥ 6♣ 7♠
  У соперника:  Хай: Пара королей   |   Лоу не собрано (нужно 5 разных карт от восьмёрки и ниже)

Ваша equity: 98.3%   (точный перебор)
  весь банк: 96.6%   часть банка: 3.4%   ничего: 0.0%
  хай-половина: 96.6%   лоу-половина: 100.0%
  забрали весь банк («скуп»): 96.6%   лоу ни у кого: 0.0%
  соперник 1: 1.7%
```

(Excerpt.) The hero has a 7-high straight and a 7-6-5-2-A low, using exactly
two hole cards for each half. They win the whole low half on every runout and
the high half 96.6% of the time, for 98.3% total equity.

### Example: hand descriptions under lowball rules

```text
$ python3 poker.py 27 hand Ah5h4h3h2h
  Комбинация: Флеш до туза — в 2-7 это плохо        # ace-high flush: bad in 2-7

$ python3 poker.py razz hand As2h3d4c5sKhKd
  Комбинация: Лоу 5-4-3-2-A (старшая 5)             # the wheel, best razz hand
```

## How equity is computed

One engine in `core/equity.py` handles every variant. It does not know the
rules itself. It gets a `Variant` object (`core/variant.py`) that gives the
deck, the hole and board sizes, the win mode (`high`, `low` or `split`), and
the evaluator functions.

1. **Pot shares.** For one complete deal, `pot_shares()` scores every hand.
   In `high` mode the best score wins, in `low` mode the lowest. In `split`
   mode half the pot goes to the best high and half to the best qualifying
   low, and the high hand takes everything if nobody qualifies. Tied hands
   share their part equally, so chops and quartered pots come out exactly.
   Equity is the average share over all deals.
2. **Exact enumeration** is used when every player's hole cards are known and
   the number of possible remaining boards is at most `EXACT_LIMIT = 150,000`.
   In practice that means the flop, turn and river in the board games, and
   fully known hands in stud and draw. Every remaining board is dealt once.
3. **Monte Carlo** is used otherwise: preflop in hold'em and Omaha, or when
   any hole card is unknown. Each trial draws the missing board and hole cards
   without replacement from the remaining deck, using `random.Random(seed)`.
   The default number of trials depends on the variant: 25,000 for hold'em
   and short deck, 8,000 for Omaha, 6,000 for Omaha hi-lo and 20,000 for the
   rest. Pass `seed=` to `core.equity.equity()` for reproducible results.

Hand evaluators:

- `core/evaluator.py` scores the best five of 5–7 cards and returns a
  comparable tuple `(category, tie-breakers...)`. It works on 7 cards
  directly instead of trying all 21 five-card subsets.
- Omaha tries all 6 × 10 = 60 combinations of 2 hole + 3 board cards. The
  Omaha hi-lo low uses a faster rank-only search, which the tests check
  against the card-by-card search.
- `short_deck/rules.py` has its own evaluator with the reordered categories
  and the A-6-7-8-9 straight.
- `core/lowball.py` has the A-5 (razz), 8-or-better, 2-7 and badugi scores.
  For these, a lower score is better.

## Correctness

```sh
python -m pytest           # full suite, about 20 s
python -m pytest -m "not slow"   # skip the two full preflop enumerations
python3 selftest.py        # original built-in self-test (540 checks)
```

The pytest suite (`tests/`) has 116 tests:

- **Published equities.** A full enumeration of all 1,712,304 preflop
  boards reproduces DeucesCracked's exact table to four decimal places. For
  example, A♥A♠ vs K♦K♣ is 81.06% win, 18.55% loss and 0.38% tie. Seeded
  Monte Carlo runs must land within 1 pp of the same table. Sources are cited
  in `tests/test_equity.py`.
- **Exact results checked by hand.** These include 9 outs out of 44 cards on
  the turn, boards that play (chops), three-way splits, quartered Omaha hi-lo
  pots, and hands where nobody makes a low.
- **Independent reference implementations.** The hold'em and short deck
  evaluators are compared with a naive brute-force classifier on thousands of
  seeded random hands.
- **Rule edge cases.** These cover Omaha's "exactly two" rule (no flush with
  one suited hole card, no quads from four board aces), counterfeited lows,
  the 8-or-better qualifier, the ace in 2-7 and razz, and badugi with pairs
  and repeated suits.
- **Regression tests** for the bugs listed in [CHANGELOG.md](CHANGELOG.md).

CI runs ruff and pytest on Python 3.10–3.13.

## Performance

Measured on an Apple M4 with CPython 3.12.13 (best of 3 runs, single thread):

| Situation | Method | Time |
|---|---|---|
| Hold'em, AA vs KK preflop | Monte Carlo, 25,000 deals | 0.15 s |
| Hold'em, flop, both hands known | exact, 990 runouts | < 0.01 s |
| Omaha, flop, both hands known | exact, 820 runouts | 0.16 s |
| Razz, 3 vs 3 known cards | Monte Carlo, 20,000 deals | 1.38 s |
| Omaha hi-lo vs a random hand, preflop | Monte Carlo, 6,000 deals | 2.39 s |
| Hold'em, AA vs KK preflop | exact, 1,712,304 boards (test only) | 7.9 s |

## Limitations

- The user interface and all teaching material are in Russian.
- The evaluator is pure Python with no lookup tables, so it is much slower
  than C tools such as PokerStove. Preflop hold'em and Omaha always use Monte
  Carlo from the CLI.
- The CLI does not expose a seed, so Monte Carlo results vary slightly from
  run to run. The standard error at 25,000 deals is about 0.3 pp.
- Exact enumeration needs all hole cards to be known.
- Opponents are given as specific cards or as random hands. There are no
  hand ranges (such as "top 10%" or "QQ+, AK").
- In the draw games (five-card draw, 2-7, badugi), missing cards are dealt
  once at random. That is one draw with no drawing strategy, not a model of
  triple draw.
- In stud and razz, folded or exposed cards of players outside the hand
  cannot be entered as dead cards.
- Short deck uses the "trips beat a straight" ranking. Some rooms use the
  opposite.
- Stud hi-lo (Stud/8) is not included.

## Project layout

```
poker.py            common entry point (menu and CLI dispatch)
trainer.py          legacy entry point, forwards to poker.py
selftest.py         built-in self-test (python3 poker.py test)
core/               cards, evaluators, lowball systems, equity engine, CLI, quizzes, glossary
<variant>/          rules.py, lessons.py, equity_calculator.py, README.md (Russian)
tests/              pytest suite
```

## License

[MIT](LICENSE) © amandykovxd
