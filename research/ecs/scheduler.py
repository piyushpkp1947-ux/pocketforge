"""Evidence-Credit Scheduler prototype.

This module is deliberately training-free. It makes the resource-allocation
policy explicit so it can be compared with fixed retrieve/think/verify
baselines. It is not yet a claim of novelty.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Iterable, Optional


class ActionKind(str, Enum):
    RETRIEVE = "retrieve"
    REASON = "reason"
    VALIDATE = "validate"
    VERIFY = "verify"
    STOP = "stop"


@dataclass(frozen=True)
class Action:
    action_id: str
    kind: ActionKind
    bytes_cost: int = 0
    token_cost: int = 0
    time_cost_ms: int = 0
    prior_value: float = 0.0
    provenance: float = 0.0
    lexical_match: float = 0.0
    graph_relevance: float = 0.0
    requires_reasoning: bool = False


@dataclass
class Credits:
    bytes_remaining: int
    tokens_remaining: int
    time_remaining_ms: int

    def can_spend(self, action: Action) -> bool:
        return (
            action.bytes_cost <= self.bytes_remaining
            and action.token_cost <= self.tokens_remaining
            and action.time_cost_ms <= self.time_remaining_ms
        )

    def spend(self, action: Action) -> None:
        if not self.can_spend(action):
            raise ValueError(f"insufficient credits for {action.action_id}")
        self.bytes_remaining -= action.bytes_cost
        self.tokens_remaining -= action.token_cost
        self.time_remaining_ms -= action.time_cost_ms


@dataclass
class SchedulerState:
    credits: Credits
    verifier_failures: int = 0
    verifier_successes: int = 0
    used_action_ids: list[str] = field(default_factory=list)
    action_kinds: Dict[str, ActionKind] = field(default_factory=dict)
    family_values: Dict[ActionKind, float] = field(default_factory=dict)


class EvidenceCreditScheduler:
    """Select the highest expected verified value per remaining credit.

    The update rule is intentionally simple and inspectable. A later research
    experiment may replace it, but must retain this fixed policy as a baseline.
    """

    def __init__(self, state: SchedulerState, *, min_value: float = 0.01):
        self.state = state
        self.min_value = min_value

    @staticmethod
    def _cost(action: Action) -> float:
        # Normalize heterogeneous resources. The coefficients are explicit and
        # can be preregistered/frozen for an experiment.
        return (
            action.bytes_cost / 1_000_000
            + action.token_cost / 1_000
            + action.time_cost_ms / 100_000
        )

    def _value(self, action: Action) -> float:
        family_adjustment = self.state.family_values.get(action.kind, 0.0)
        evidence = 0.35 * action.provenance + 0.25 * action.lexical_match + 0.25 * action.graph_relevance
        return max(0.0, action.prior_value + evidence + family_adjustment)

    def choose(self, actions: Iterable[Action]) -> Action:
        actions = list(actions)
        feasible = [
            action
            for action in actions
            if self.state.credits.can_spend(action)
            and action.action_id not in self.state.used_action_ids
            and not (
                action.kind in (ActionKind.VALIDATE, ActionKind.VERIFY)
                and not any(
                    used_kind is ActionKind.REASON
                    for used_id in self.state.used_action_ids
                    for used_kind in (self.state.action_kinds.get(used_id),)
                )
            )
            and not (
                action.kind is ActionKind.VERIFY
                and not any(kind is ActionKind.VALIDATE for kind in self.state.action_kinds.values())
            )
        ]
        scored = []
        for action in feasible:
            cost = self._cost(action)
            if cost > 0:
                scored.append((self._value(action) / cost, action))
        if not scored:
            return Action("stop", ActionKind.STOP)
        score, action = max(scored, key=lambda item: (item[0], item[1].action_id))
        if score < self.min_value:
            return Action("stop", ActionKind.STOP)
        self.state.credits.spend(action)
        self.state.used_action_ids.append(action.action_id)
        self.state.action_kinds[action.action_id] = action.kind
        return action

    def observe_verifier(self, action: Action, *, passed: bool) -> None:
        if passed:
            self.state.verifier_successes += 1
            delta = 0.10
        else:
            self.state.verifier_failures += 1
            delta = -0.05
        self.state.family_values[action.kind] = self.state.family_values.get(action.kind, 0.0) + delta


def default_actions() -> list[Action]:
    """Small initial action menu used by the development experiment."""
    return [
        Action("issue_symbols", ActionKind.RETRIEVE, bytes_cost=20_000, token_cost=100, time_cost_ms=200, prior_value=.20, lexical_match=.9),
        Action("graph_neighbours", ActionKind.RETRIEVE, bytes_cost=35_000, token_cost=160, time_cost_ms=300, prior_value=.15, graph_relevance=.8),
        Action("verified_memory", ActionKind.RETRIEVE, bytes_cost=15_000, token_cost=80, time_cost_ms=150, prior_value=.12, provenance=.9),
        Action("no_think_patch", ActionKind.REASON, bytes_cost=80_000, token_cost=600, time_cost_ms=30_000, prior_value=.30, requires_reasoning=False),
        Action("short_think_repair", ActionKind.REASON, bytes_cost=100_000, token_cost=1_200, time_cost_ms=45_000, prior_value=.22, requires_reasoning=True),
        Action("parse_patch", ActionKind.VALIDATE, token_cost=5, time_cost_ms=100, prior_value=.30),
        Action("run_targeted_tests", ActionKind.VERIFY, token_cost=20, time_cost_ms=5_000, prior_value=.35),
    ]
