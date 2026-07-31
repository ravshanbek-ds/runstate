# Ingest run notes

Running log of what the unattended jobs actually hit, so the retry work has
something concrete to point at rather than guesses.

## 2026-07-30

- Long poll against the source API returned `429` in bursts rather than
  steadily. Retrying immediately made it worse, which is what pushed me toward
  jitter instead of a fixed sleep.
- One feed came back `451` from a single region. Retried the full six attempts
  before giving up, which wasted about four minutes per key. That status needs
  to be terminal.
- Job was killed partway through and restarted from the top. Roughly forty
  minutes of quota spent re-fetching keys that had already succeeded.
