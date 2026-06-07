# agent-turn-counter

[![CI](https://github.com/MukundaKatta/agent-turn-counter/actions/workflows/ci.yml/badge.svg)](https://github.com/MukundaKatta/agent-turn-counter/actions/workflows/ci.yml)

Count agent loop turns and enforce a maximum. Zero dependencies.

Long-running agent loops (tool-use loops, ReAct loops, autonomous planners) can
spin forever if a stop condition never fires. `TurnCounter` gives you a tiny,
explicit guard: call `tick()` once per turn and it raises `TurnLimitExceeded`
the moment you go past your budget, so a runaway loop fails fast instead of
burning tokens.

## Install

```bash
pip install agent-turn-counter
```

Requires Python 3.10+.

## Usage

```python
from agent_turn_counter import TurnCounter

counter = TurnCounter(max_turns=50)

while True:
    counter.tick()  # raises TurnLimitExceeded once it goes past 50
    response = client.messages.create(...)
    if stop_condition(response):
        break
```

`tick()` increments first, then checks: the limit is the number of turns you
*allow*. With `max_turns=50`, the 50th `tick()` succeeds and the 51st raises.

### Handle the limit instead of raising

```python
from agent_turn_counter import TurnCounter, TurnLimitExceeded

counter = TurnCounter(max_turns=50)

try:
    while not done:
        counter.tick()
        done = step()
except TurnLimitExceeded as exc:
    print(f"gave up after {exc.count} turns (max {exc.max_turns})")
```

Or avoid the exception entirely and branch on the counter's state:

```python
counter = TurnCounter(max_turns=50, raise_on_limit=False)

while counter.ok and not done:
    counter.tick()
    done = step()

if counter.over_limit:
    print("hit the turn budget")
```

## API

```python
c = TurnCounter(max_turns=50, label="research", raise_on_limit=True)

c.tick()         # increment; raises if over limit
c.tick(n=3)      # advance by n
c.count          # current count
c.remaining      # turns left (None if unlimited)
c.ok             # True if within limit
c.pct_used       # 0.0–1.0
c.at_limit       # exactly at max
c.over_limit     # past max
c.check()        # check without incrementing
c.reset()
c.summary()      # TurnSummary dataclass
```

`TurnCounter` also implements `__len__`, `__int__`, `__bool__`, and `__repr__`,
so `len(c)` / `int(c)` give the current count and `bool(c)` is `True` while the
counter is within its limit.

`make_turn_counter(max_turns, *, label="", raise_on_limit=True)` is a small
convenience constructor for the common "hard limit" case.

## Development

Run the test suite with the standard library only (no third-party deps needed):

```bash
python3 -m unittest discover -s tests
```

## Zero dependencies

Standard library only: `dataclasses`. Nothing else.
