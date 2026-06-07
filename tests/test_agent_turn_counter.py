"""Tests for agent-turn-counter.

Uses only the Python standard library (``unittest``) so the suite runs with::

    python3 -m unittest discover -s tests

without any third-party dependencies. The package lives under ``src/`` and may
not be installed, so we add it to ``sys.path`` before importing.
"""

import os
import sys
import unittest

# Make the package importable from a source checkout without installing it.
_SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from agent_turn_counter import (  # noqa: E402
    TurnCounter,
    TurnLimitExceeded,
    TurnSummary,
    make_turn_counter,
)


class TestBasicTick(unittest.TestCase):
    def test_initial_count_zero(self):
        c = TurnCounter()
        self.assertEqual(c.count, 0)

    def test_tick_increments(self):
        c = TurnCounter()
        c.tick()
        self.assertEqual(c.count, 1)

    def test_tick_multiple(self):
        c = TurnCounter()
        c.tick()
        c.tick()
        c.tick()
        self.assertEqual(c.count, 3)

    def test_tick_n(self):
        c = TurnCounter()
        c.tick(5)
        self.assertEqual(c.count, 5)

    def test_tick_n_zero_raises(self):
        c = TurnCounter()
        with self.assertRaises(ValueError):
            c.tick(0)

    def test_tick_n_negative_raises(self):
        c = TurnCounter()
        with self.assertRaises(ValueError):
            c.tick(-1)

    def test_tick_returns_self(self):
        c = TurnCounter()
        result = c.tick()
        self.assertIs(result, c)

    def test_tick_chaining(self):
        c = TurnCounter(max_turns=10)
        c.tick().tick().tick()
        self.assertEqual(c.count, 3)


class TestUnlimited(unittest.TestCase):
    def test_unlimited_no_raise(self):
        c = TurnCounter()
        for _ in range(1000):
            c.tick()
        self.assertEqual(c.count, 1000)
        self.assertTrue(c.ok)

    def test_unlimited_remaining_none(self):
        c = TurnCounter()
        self.assertIsNone(c.remaining)

    def test_unlimited_pct_used(self):
        c = TurnCounter()
        self.assertEqual(c.pct_used, 0.0)

    def test_unlimited_check_true(self):
        c = TurnCounter()
        c.tick(100)
        self.assertTrue(c.check())


class TestLimitEnforcement(unittest.TestCase):
    def test_raises_at_limit_plus_one(self):
        c = TurnCounter(max_turns=3)
        c.tick()
        c.tick()
        c.tick()
        with self.assertRaises(TurnLimitExceeded):
            c.tick()

    def test_exactly_at_limit_no_raise(self):
        c = TurnCounter(max_turns=3)
        c.tick()
        c.tick()
        c.tick()
        # count == 3 == max_turns, no raise
        self.assertEqual(c.count, 3)

    def test_raise_on_limit_false(self):
        c = TurnCounter(max_turns=2, raise_on_limit=False)
        c.tick()
        c.tick()
        c.tick()  # over limit, but no raise
        self.assertEqual(c.count, 3)

    def test_max_turns_one(self):
        c = TurnCounter(max_turns=1)
        c.tick()
        with self.assertRaises(TurnLimitExceeded):
            c.tick()

    def test_max_turns_zero_raises(self):
        with self.assertRaises(ValueError):
            TurnCounter(max_turns=0)

    def test_max_turns_negative_raises(self):
        with self.assertRaises(ValueError):
            TurnCounter(max_turns=-5)

    def test_tick_n_overshoots_limit_raises(self):
        c = TurnCounter(max_turns=3)
        with self.assertRaises(TurnLimitExceeded):
            c.tick(10)
        # The overshooting count is still recorded.
        self.assertEqual(c.count, 10)


class TestExceptionAttributes(unittest.TestCase):
    def test_exception_count(self):
        c = TurnCounter(max_turns=2)
        c.tick()
        c.tick()
        with self.assertRaises(TurnLimitExceeded) as ctx:
            c.tick()
        self.assertEqual(ctx.exception.count, 3)
        self.assertEqual(ctx.exception.max_turns, 2)

    def test_exception_str(self):
        exc = TurnLimitExceeded(51, 50)
        self.assertIn("51", str(exc))
        self.assertIn("50", str(exc))

    def test_exception_is_exception_subclass(self):
        self.assertTrue(issubclass(TurnLimitExceeded, Exception))


class TestRemainingPctOk(unittest.TestCase):
    def test_remaining_full(self):
        c = TurnCounter(max_turns=10)
        self.assertEqual(c.remaining, 10)

    def test_remaining_after_ticks(self):
        c = TurnCounter(max_turns=10)
        c.tick()
        c.tick()
        self.assertEqual(c.remaining, 8)

    def test_remaining_at_limit(self):
        c = TurnCounter(max_turns=3)
        c.tick()
        c.tick()
        c.tick()
        self.assertEqual(c.remaining, 0)

    def test_remaining_never_negative(self):
        c = TurnCounter(max_turns=2, raise_on_limit=False)
        c.tick()
        c.tick()
        c.tick()  # over the limit
        self.assertEqual(c.remaining, 0)

    def test_ok_under_limit(self):
        c = TurnCounter(max_turns=5)
        c.tick()
        self.assertTrue(c.ok)

    def test_ok_at_limit(self):
        c = TurnCounter(max_turns=3)
        c.tick()
        c.tick()
        c.tick()
        self.assertTrue(c.ok)  # at limit, not over

    def test_ok_over_limit(self):
        c = TurnCounter(max_turns=2, raise_on_limit=False)
        c.tick()
        c.tick()
        c.tick()
        self.assertFalse(c.ok)

    def test_pct_used(self):
        c = TurnCounter(max_turns=10)
        c.tick()
        c.tick()
        self.assertAlmostEqual(c.pct_used, 0.2)

    def test_pct_used_at_limit(self):
        c = TurnCounter(max_turns=4)
        for _ in range(4):
            c.tick()
        self.assertAlmostEqual(c.pct_used, 1.0)

    def test_pct_used_over_limit_capped(self):
        c = TurnCounter(max_turns=2, raise_on_limit=False)
        c.tick()
        c.tick()
        c.tick()  # over
        self.assertAlmostEqual(c.pct_used, 1.0)


class TestAtOverLimit(unittest.TestCase):
    def test_at_limit_true(self):
        c = TurnCounter(max_turns=3)
        c.tick()
        c.tick()
        c.tick()
        self.assertTrue(c.at_limit)

    def test_at_limit_false_under(self):
        c = TurnCounter(max_turns=3)
        c.tick()
        self.assertFalse(c.at_limit)

    def test_at_limit_false_unlimited(self):
        c = TurnCounter()
        self.assertFalse(c.at_limit)

    def test_over_limit_true(self):
        c = TurnCounter(max_turns=2, raise_on_limit=False)
        c.tick()
        c.tick()
        c.tick()
        self.assertTrue(c.over_limit)

    def test_over_limit_false(self):
        c = TurnCounter(max_turns=5)
        c.tick()
        self.assertFalse(c.over_limit)

    def test_over_limit_false_unlimited(self):
        c = TurnCounter()
        c.tick(1000)
        self.assertFalse(c.over_limit)


class TestReset(unittest.TestCase):
    def test_reset_clears_count(self):
        c = TurnCounter(max_turns=5)
        c.tick()
        c.tick()
        c.reset()
        self.assertEqual(c.count, 0)

    def test_reset_allows_reuse(self):
        c = TurnCounter(max_turns=2)
        c.tick()
        c.tick()
        c.reset()
        c.tick()
        c.tick()
        with self.assertRaises(TurnLimitExceeded):
            c.tick()

    def test_reset_returns_self(self):
        c = TurnCounter()
        self.assertIs(c.reset(), c)


class TestOnLimitCallback(unittest.TestCase):
    def test_on_limit_called(self):
        called = []

        def callback(counter):
            called.append(counter.count)

        c = TurnCounter(max_turns=2, on_limit=callback)
        c.tick()
        c.tick()
        with self.assertRaises(TurnLimitExceeded):
            c.tick()
        self.assertEqual(called, [3])

    def test_on_limit_no_raise(self):
        called = []

        def callback(counter):
            called.append("fired")

        c = TurnCounter(max_turns=1, on_limit=callback, raise_on_limit=False)
        c.tick()
        c.tick()  # over limit
        self.assertIn("fired", called)

    def test_on_limit_not_called_under_limit(self):
        called = []

        def callback(counter):
            called.append("fired")

        c = TurnCounter(max_turns=5, on_limit=callback)
        c.tick()
        c.tick()
        self.assertEqual(called, [])

    def test_on_limit_fires_on_overshoot(self):
        called = []

        def callback(counter):
            called.append(counter.count)

        c = TurnCounter(max_turns=3, on_limit=callback, raise_on_limit=False)
        c.tick(10)
        self.assertEqual(called, [10])


class TestCheck(unittest.TestCase):
    def test_check_true_under_limit(self):
        c = TurnCounter(max_turns=5)
        c.tick()
        self.assertTrue(c.check())

    def test_check_true_unlimited(self):
        c = TurnCounter()
        self.assertTrue(c.check())

    def test_check_false_over_limit(self):
        c = TurnCounter(max_turns=2, raise_on_limit=False)
        c.tick()
        c.tick()
        c.tick()
        self.assertFalse(c.check())

    def test_check_does_not_increment(self):
        c = TurnCounter(max_turns=5)
        c.tick()
        c.check()
        c.check()
        self.assertEqual(c.count, 1)


class TestSummary(unittest.TestCase):
    def test_summary_fields(self):
        c = TurnCounter(max_turns=10)
        c.tick()
        c.tick()
        s = c.summary()
        self.assertIsInstance(s, TurnSummary)
        self.assertEqual(s.count, 2)
        self.assertEqual(s.max_turns, 10)
        self.assertEqual(s.remaining, 8)
        self.assertIs(s.ok, True)
        self.assertAlmostEqual(s.pct_used, 0.2)

    def test_summary_unlimited(self):
        c = TurnCounter()
        c.tick()
        s = c.summary()
        self.assertEqual(s.count, 1)
        self.assertIsNone(s.max_turns)
        self.assertIsNone(s.remaining)
        self.assertIs(s.ok, True)
        self.assertEqual(s.pct_used, 0.0)


class TestSpecialMethods(unittest.TestCase):
    def test_len(self):
        c = TurnCounter()
        c.tick()
        c.tick()
        self.assertEqual(len(c), 2)

    def test_int(self):
        c = TurnCounter()
        c.tick()
        self.assertEqual(int(c), 1)

    def test_bool_true(self):
        c = TurnCounter(max_turns=5)
        c.tick()
        self.assertIs(bool(c), True)

    def test_bool_false_over_limit(self):
        c = TurnCounter(max_turns=2, raise_on_limit=False)
        c.tick()
        c.tick()
        c.tick()
        self.assertIs(bool(c), False)

    def test_repr_with_limit_and_label(self):
        c = TurnCounter(max_turns=10, label="research")
        c.tick()
        r = repr(c)
        self.assertIn("TurnCounter", r)
        self.assertIn("1", r)
        self.assertIn("10", r)
        self.assertIn("research", r)

    def test_repr_unlimited_no_label(self):
        c = TurnCounter()
        c.tick()
        r = repr(c)
        self.assertIn("TurnCounter", r)
        self.assertNotIn("/", r)
        self.assertNotIn("[", r)


class TestMakeTurnCounter(unittest.TestCase):
    def test_make_turn_counter(self):
        c = make_turn_counter(20, label="task")
        self.assertEqual(c.max_turns, 20)
        self.assertEqual(c.label, "task")
        self.assertEqual(c.count, 0)

    def test_make_turn_counter_enforces_limit(self):
        c = make_turn_counter(1)
        c.tick()
        with self.assertRaises(TurnLimitExceeded):
            c.tick()

    def test_make_turn_counter_raise_on_limit_false(self):
        c = make_turn_counter(1, raise_on_limit=False)
        c.tick()
        c.tick()  # over the limit, no raise
        self.assertFalse(c.ok)


class TestRealisticLoop(unittest.TestCase):
    """Exercise the documented agent-loop usage pattern end-to-end."""

    def test_loop_stops_at_limit(self):
        c = TurnCounter(max_turns=5)
        turns_run = 0
        with self.assertRaises(TurnLimitExceeded):
            while True:
                c.tick()
                turns_run += 1
        # 5 successful ticks, then the 6th raises.
        self.assertEqual(turns_run, 5)
        self.assertEqual(c.count, 6)

    def test_loop_with_natural_stop(self):
        c = TurnCounter(max_turns=10)
        responses = ["work", "work", "done"]
        for r in responses:
            c.tick()
            if r == "done":
                break
        self.assertEqual(c.count, 3)
        self.assertTrue(c.ok)


if __name__ == "__main__":
    unittest.main()
