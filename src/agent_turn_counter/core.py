"""Count agent loop turns and enforce a maximum turn limit.

Zero dependencies — standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


class TurnLimitExceeded(Exception):
    """Raised when the agent loop exceeds its maximum turn count."""

    def __init__(self, count: int, max_turns: int) -> None:
        self.count = count
        self.max_turns = max_turns
        super().__init__(f"turn limit exceeded: {count} turns reached (max={max_turns})")


@dataclass
class TurnSummary:
    """Summary of turn counter state."""

    count: int
    max_turns: int | None
    remaining: int | None
    ok: bool
    pct_used: float


class TurnCounter:
    """Count agent loop turns and raise when a maximum is exceeded.

    Example::

        counter = TurnCounter(max_turns=50)

        while True:
            counter.tick()  # raises TurnLimitExceeded at turn 51
            response = client.messages.create(...)
            if stop_condition(response):
                break
    """

    def __init__(
        self,
        max_turns: int | None = None,
        *,
        label: str = "",
        on_limit: Callable[["TurnCounter"], None] | None = None,
        raise_on_limit: bool = True,
    ) -> None:
        """
        Args:
            max_turns: maximum allowed turns; None means unlimited.
            label: optional human-readable label for logging.
            on_limit: optional callback called just before raising (or instead of,
                if raise_on_limit=False).
            raise_on_limit: if True (default), raise TurnLimitExceeded when over max.
        """
        if max_turns is not None and max_turns < 1:
            raise ValueError("max_turns must be >= 1")
        self.max_turns = max_turns
        self.label = label
        self.raise_on_limit = raise_on_limit
        self._on_limit = on_limit
        self._count = 0

    # ------------------------------------------------------------------
    # Core API
    # ------------------------------------------------------------------

    def tick(self, n: int = 1) -> "TurnCounter":
        """Increment the turn count by n and check the limit.

        Args:
            n: number of turns to advance (default 1).

        Returns:
            self (for chaining).

        Raises:
            TurnLimitExceeded: if raise_on_limit=True and new count exceeds max_turns.
        """
        if n < 1:
            raise ValueError("n must be >= 1")
        self._count += n
        if self.max_turns is not None and self._count > self.max_turns:
            if self._on_limit is not None:
                self._on_limit(self)
            if self.raise_on_limit:
                raise TurnLimitExceeded(self._count, self.max_turns)
        return self

    def check(self) -> bool:
        """Return True if the counter is within its limit (or unlimited).

        Does NOT increment.
        """
        if self.max_turns is None:
            return True
        return self._count <= self.max_turns

    def reset(self) -> "TurnCounter":
        """Reset the count to zero."""
        self._count = 0
        return self

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def count(self) -> int:
        """Current turn count."""
        return self._count

    @property
    def ok(self) -> bool:
        """True if the counter has not exceeded its limit."""
        return self.check()

    @property
    def remaining(self) -> int | None:
        """Remaining turns before limit (None if unlimited)."""
        if self.max_turns is None:
            return None
        return max(0, self.max_turns - self._count)

    @property
    def pct_used(self) -> float:
        """Fraction of max_turns used (0.0 if unlimited or count=0)."""
        if self.max_turns is None or self.max_turns == 0:
            return 0.0
        return min(1.0, self._count / self.max_turns)

    @property
    def at_limit(self) -> bool:
        """True if exactly at the max_turns limit."""
        if self.max_turns is None:
            return False
        return self._count == self.max_turns

    @property
    def over_limit(self) -> bool:
        """True if over the max_turns limit."""
        if self.max_turns is None:
            return False
        return self._count > self.max_turns

    # ------------------------------------------------------------------
    # Summary / repr
    # ------------------------------------------------------------------

    def summary(self) -> TurnSummary:
        return TurnSummary(
            count=self._count,
            max_turns=self.max_turns,
            remaining=self.remaining,
            ok=self.ok,
            pct_used=self.pct_used,
        )

    def __repr__(self) -> str:
        limit = f"/{self.max_turns}" if self.max_turns is not None else ""
        label = f" [{self.label}]" if self.label else ""
        return f"TurnCounter({self._count}{limit}{label})"

    def __len__(self) -> int:
        return self._count

    def __int__(self) -> int:
        return self._count

    def __bool__(self) -> bool:
        return self.ok


def make_turn_counter(
    max_turns: int,
    *,
    label: str = "",
    raise_on_limit: bool = True,
) -> TurnCounter:
    """Convenience constructor for a turn counter with a hard limit."""
    return TurnCounter(max_turns=max_turns, label=label, raise_on_limit=raise_on_limit)
