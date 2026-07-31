# runstate

Two small pieces I kept rewriting in every scraper and scheduled job: a retry
policy that respects rate limits, and a checkpoint file that survives a kill.

Scheduled jobs die in boring ways. The host reboots, an API starts returning
429, a feed goes 451 in one region. Without checkpointing, the next run starts
from zero and burns the same quota again.

## Install

```bash
pip install -e ".[dev]"
```

## Backoff

```python
from runstate import Policy, delay_for, should_retry

policy = Policy(base=1.0, factor=2.0, max_delay=60.0, attempts=6)

for attempt in range(1, policy.attempts + 1):
    response = fetch(url)
    if response.status == 200:
        break
    if not should_retry(response.status, attempt, policy):
        raise RuntimeError(f"giving up on {response.status}")
    time.sleep(delay_for(attempt, policy, response.retry_after))
```

Notes on the defaults:

- `451` is terminal, not retryable. It is a legal block; waiting never helps.
- An unknown status is terminal too. Optimistic guessing just spends the
  attempt budget on something that was never going to succeed.
- `Retry-After` wins when present, but is clamped to `max_delay` so a broken
  header cannot park the run for an hour.
- Delays use full jitter, so a fleet of workers rate-limited on the same tick
  does not come back in lockstep.

## Checkpoints

```python
from runstate import Checkpoint

cp = Checkpoint(".state/ingest.json")

for key in cp.pending(all_keys):
    process(key)
    cp.mark_done(key)
```

Writes go to a temp file and are renamed into place, so a process killed
mid-write leaves the last good checkpoint rather than a truncated one. A
corrupt file loads as empty instead of raising, because resume time is the
worst moment to crash.

## Tests

```bash
pytest
```
