"""Crash-safe progress files so a killed run resumes instead of restarting."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


class Checkpoint:
    """A small JSON file recording how far a job got.

    Writes are atomic: the payload lands in a sibling temp file which is then
    renamed over the target. A process killed mid-write leaves the previous
    good checkpoint intact rather than a truncated one.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        """Return the stored state, or an empty dict if there is none.

        A corrupt file is treated as absent. The alternative is crashing on
        resume, which is the one moment the caller most needs to make progress.
        """
        try:
            with self.path.open(encoding="utf-8") as fh:
                state = json.load(fh)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
        return state if isinstance(state, dict) else {}

    def save(self, state: dict[str, Any]) -> None:
        """Atomically replace the checkpoint with `state`."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(state, fh, indent=2, sort_keys=True)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise

    def mark_done(self, key: str) -> None:
        """Record `key` as completed."""
        state = self.load()
        done = set(state.get("done", []))
        done.add(key)
        state["done"] = sorted(done)
        self.save(state)

    def pending(self, keys: list[str]) -> list[str]:
        """Filter `keys` down to the ones not yet marked done, order preserved."""
        done = set(self.load().get("done", []))
        return [k for k in keys if k not in done]

    def clear(self) -> None:
        """Drop the checkpoint entirely."""
        self.path.unlink(missing_ok=True)
