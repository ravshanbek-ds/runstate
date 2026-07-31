"""runstate - keep long unattended jobs resumable and polite to APIs."""
from __future__ import annotations

from .backoff import RETRYABLE, TERMINAL, Policy, delay_for, should_retry
from .checkpoint import Checkpoint

__version__ = "0.1.0"

__all__ = [
    "Checkpoint",
    "Policy",
    "RETRYABLE",
    "TERMINAL",
    "delay_for",
    "should_retry",
]
