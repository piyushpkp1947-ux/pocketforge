"""Failure-calibrated context selection for CPU-local inference.

The estimator is deliberately conservative: it uses an observed native
allocation size as a lower bound for KV/context pressure and never claims that
the estimate is a complete model-memory predictor.
"""

from __future__ import annotations

from dataclasses import dataclass
import re


_BUFFER_RE = re.compile(r"(?:buffer|cache).*?size\s+(\d+)", re.IGNORECASE)


@dataclass
class ContextBudgetPolicy:
    requested_context: int = 4096
    minimum_context: int = 512
    safety_factor: float = 1.25
    observed_context: int | None = None
    observed_buffer_bytes: int | None = None

    def learn_from_error(self, error: str, *, context_tokens: int) -> bool:
        match = _BUFFER_RE.search(error)
        if not match or context_tokens <= 0:
            return False
        self.observed_context = context_tokens
        self.observed_buffer_bytes = int(match.group(1))
        return True

    def estimated_buffer(self, context_tokens: int) -> int | None:
        if not self.observed_context or not self.observed_buffer_bytes:
            return None
        # Linear KV-pressure approximation, rounded up and safety padded.
        return int(self.observed_buffer_bytes * context_tokens / self.observed_context * self.safety_factor)

    def choose_fallback(self, available_physical: int, available_pagefile: int) -> int | None:
        if not self.observed_context or not self.observed_buffer_bytes:
            return None
        budget = min(available_physical, available_pagefile)
        candidates = [self.observed_context // 2, self.minimum_context]
        for context in sorted(set(candidates), reverse=True):
            estimate = self.estimated_buffer(context)
            if estimate is not None and estimate < budget:
                return context
        return None
