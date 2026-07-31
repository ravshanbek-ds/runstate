# Retry behaviour notes

Follow-up to the first entry, focused on what the backoff curve did once it
was capped.

## 2026-07-31

- With `factor=2.0` and no ceiling, attempt six landed at 32s and attempt eight
  would have been over two minutes. Capping at `max_delay=60` keeps the tail
  bounded without hurting the early retries.
- Some responses carry `Retry-After` and it is usually more accurate than the
  local guess, so it takes priority. Clamping it anyway: one source sent back a
  value in the thousands.
- Full jitter over the window beat equal jitter here, purely because several
  workers get limited on the same tick and need to spread out.
- Checkpoint resume now skips completed keys, so the killed-run case from
  entry 1 costs a restart rather than the whole quota.
