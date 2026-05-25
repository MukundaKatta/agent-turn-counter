"""Tests for agent-turn-counter."""

import pytest

from agent_turn_counter import TurnCounter, TurnLimitExceeded, TurnSummary, make_turn_counter


# ---------------------------------------------------------------------------
# Basic tick behavior
# ---------------------------------------------------------------------------

def test_initial_count_zero():
    c = TurnCounter()
    assert c.count == 0

def test_tick_increments():
    c = TurnCounter()
    c.tick()
    assert c.count == 1

def test_tick_multiple():
    c = TurnCounter()
    c.tick()
    c.tick()
    c.tick()
    assert c.count == 3

def test_tick_n():
    c = TurnCounter()
    c.tick(5)
    assert c.count == 5

def test_tick_n_zero_raises():
    c = TurnCounter()
    with pytest.raises(ValueError):
        c.tick(0)

def test_tick_n_negative_raises():
    c = TurnCounter()
    with pytest.raises(ValueError):
        c.tick(-1)

def test_tick_returns_self():
    c = TurnCounter()
    result = c.tick()
    assert result is c

def test_tick_chaining():
    c = TurnCounter(max_turns=10)
    c.tick().tick().tick()
    assert c.count == 3

# ---------------------------------------------------------------------------
# Unlimited counter
# ---------------------------------------------------------------------------

def test_unlimited_no_raise():
    c = TurnCounter()
    for _ in range(1000):
        c.tick()
    assert c.count == 1000
    assert c.ok

def test_unlimited_remaining_none():
    c = TurnCounter()
    assert c.remaining is None

def test_unlimited_pct_used():
    c = TurnCounter()
    assert c.pct_used == 0.0

# ---------------------------------------------------------------------------
# Limit enforcement
# ---------------------------------------------------------------------------

def test_raises_at_limit_plus_one():
    c = TurnCounter(max_turns=3)
    c.tick()
    c.tick()
    c.tick()
    with pytest.raises(TurnLimitExceeded):
        c.tick()

def test_exactly_at_limit_no_raise():
    c = TurnCounter(max_turns=3)
    c.tick()
    c.tick()
    c.tick()
    # count == 3 == max_turns, no raise
    assert c.count == 3

def test_raise_on_limit_false():
    c = TurnCounter(max_turns=2, raise_on_limit=False)
    c.tick()
    c.tick()
    c.tick()  # over limit, but no raise
    assert c.count == 3

def test_max_turns_one():
    c = TurnCounter(max_turns=1)
    c.tick()
    with pytest.raises(TurnLimitExceeded):
        c.tick()

def test_max_turns_zero_raises():
    with pytest.raises(ValueError):
        TurnCounter(max_turns=0)

# ---------------------------------------------------------------------------
# TurnLimitExceeded attributes
# ---------------------------------------------------------------------------

def test_exception_count():
    c = TurnCounter(max_turns=2)
    c.tick()
    c.tick()
    try:
        c.tick()
        assert False
    except TurnLimitExceeded as e:
        assert e.count == 3
        assert e.max_turns == 2

def test_exception_str():
    exc = TurnLimitExceeded(51, 50)
    assert "51" in str(exc)
    assert "50" in str(exc)

# ---------------------------------------------------------------------------
# remaining + pct_used + ok
# ---------------------------------------------------------------------------

def test_remaining_full():
    c = TurnCounter(max_turns=10)
    assert c.remaining == 10

def test_remaining_after_ticks():
    c = TurnCounter(max_turns=10)
    c.tick()
    c.tick()
    assert c.remaining == 8

def test_remaining_at_limit():
    c = TurnCounter(max_turns=3)
    c.tick()
    c.tick()
    c.tick()
    assert c.remaining == 0

def test_ok_under_limit():
    c = TurnCounter(max_turns=5)
    c.tick()
    assert c.ok

def test_ok_at_limit():
    c = TurnCounter(max_turns=3)
    c.tick()
    c.tick()
    c.tick()
    assert c.ok  # at limit, not over

def test_ok_over_limit():
    c = TurnCounter(max_turns=2, raise_on_limit=False)
    c.tick()
    c.tick()
    c.tick()
    assert not c.ok

def test_pct_used():
    c = TurnCounter(max_turns=10)
    c.tick()
    c.tick()
    assert c.pct_used == pytest.approx(0.2)

def test_pct_used_at_limit():
    c = TurnCounter(max_turns=4)
    for _ in range(4):
        c.tick()
    assert c.pct_used == pytest.approx(1.0)

def test_pct_used_over_limit_capped():
    c = TurnCounter(max_turns=2, raise_on_limit=False)
    c.tick()
    c.tick()
    c.tick()  # over
    assert c.pct_used == pytest.approx(1.0)

# ---------------------------------------------------------------------------
# at_limit + over_limit
# ---------------------------------------------------------------------------

def test_at_limit_true():
    c = TurnCounter(max_turns=3)
    c.tick()
    c.tick()
    c.tick()
    assert c.at_limit

def test_at_limit_false_under():
    c = TurnCounter(max_turns=3)
    c.tick()
    assert not c.at_limit

def test_at_limit_false_unlimited():
    c = TurnCounter()
    assert not c.at_limit

def test_over_limit_true():
    c = TurnCounter(max_turns=2, raise_on_limit=False)
    c.tick()
    c.tick()
    c.tick()
    assert c.over_limit

def test_over_limit_false():
    c = TurnCounter(max_turns=5)
    c.tick()
    assert not c.over_limit

# ---------------------------------------------------------------------------
# reset
# ---------------------------------------------------------------------------

def test_reset_clears_count():
    c = TurnCounter(max_turns=5)
    c.tick()
    c.tick()
    c.reset()
    assert c.count == 0

def test_reset_allows_reuse():
    c = TurnCounter(max_turns=2)
    c.tick()
    c.tick()
    c.reset()
    c.tick()
    c.tick()
    with pytest.raises(TurnLimitExceeded):
        c.tick()

def test_reset_returns_self():
    c = TurnCounter()
    assert c.reset() is c

# ---------------------------------------------------------------------------
# on_limit callback
# ---------------------------------------------------------------------------

def test_on_limit_called():
    called = []
    def callback(counter):
        called.append(counter.count)
    c = TurnCounter(max_turns=2, on_limit=callback)
    c.tick()
    c.tick()
    with pytest.raises(TurnLimitExceeded):
        c.tick()
    assert called == [3]

def test_on_limit_no_raise():
    called = []
    def callback(counter):
        called.append("fired")
    c = TurnCounter(max_turns=1, on_limit=callback, raise_on_limit=False)
    c.tick()
    c.tick()  # over limit
    assert "fired" in called

# ---------------------------------------------------------------------------
# check (no increment)
# ---------------------------------------------------------------------------

def test_check_true_under_limit():
    c = TurnCounter(max_turns=5)
    c.tick()
    assert c.check()

def test_check_true_unlimited():
    c = TurnCounter()
    assert c.check()

def test_check_false_over_limit():
    c = TurnCounter(max_turns=2, raise_on_limit=False)
    c.tick()
    c.tick()
    c.tick()
    assert not c.check()

# ---------------------------------------------------------------------------
# summary
# ---------------------------------------------------------------------------

def test_summary_fields():
    c = TurnCounter(max_turns=10)
    c.tick()
    c.tick()
    s = c.summary()
    assert isinstance(s, TurnSummary)
    assert s.count == 2
    assert s.max_turns == 10
    assert s.remaining == 8
    assert s.ok is True
    assert s.pct_used == pytest.approx(0.2)

# ---------------------------------------------------------------------------
# Special methods
# ---------------------------------------------------------------------------

def test_len():
    c = TurnCounter()
    c.tick()
    c.tick()
    assert len(c) == 2

def test_int():
    c = TurnCounter()
    c.tick()
    assert int(c) == 1

def test_bool_true():
    c = TurnCounter(max_turns=5)
    c.tick()
    assert bool(c) is True

def test_bool_false_over_limit():
    c = TurnCounter(max_turns=2, raise_on_limit=False)
    c.tick()
    c.tick()
    c.tick()
    assert bool(c) is False

def test_repr():
    c = TurnCounter(max_turns=10, label="research")
    c.tick()
    r = repr(c)
    assert "TurnCounter" in r
    assert "1" in r

# ---------------------------------------------------------------------------
# make_turn_counter
# ---------------------------------------------------------------------------

def test_make_turn_counter():
    c = make_turn_counter(20, label="task")
    assert c.max_turns == 20
    assert c.label == "task"
    assert c.count == 0
