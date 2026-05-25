# agent-turn-counter

Count agent loop turns and enforce a maximum. Zero dependencies.

## Install

```bash
pip install agent-turn-counter
```

## Usage

```python
from agent_turn_counter import TurnCounter

counter = TurnCounter(max_turns=50)

while True:
    counter.tick()  # raises TurnLimitExceeded at turn 51
    response = client.messages.create(...)
    if stop_condition(response):
        break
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

## Zero dependencies

Standard library only: `dataclasses`. Nothing else.
