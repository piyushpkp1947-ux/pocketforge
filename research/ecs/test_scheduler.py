from scheduler import Action, ActionKind, Credits, EvidenceCreditScheduler, SchedulerState


def test_scheduler_spends_only_feasible_credits():
    state = SchedulerState(Credits(bytes_remaining=100_000, tokens_remaining=1_000, time_remaining_ms=10_000))
    scheduler = EvidenceCreditScheduler(state)
    expensive = Action("too_expensive", ActionKind.REASON, bytes_cost=200_000, token_cost=100, time_cost_ms=1)
    cheap = Action("cheap", ActionKind.RETRIEVE, bytes_cost=10_000, token_cost=10, time_cost_ms=100, prior_value=.5)
    assert scheduler.choose([expensive, cheap]).action_id == "cheap"
    assert state.credits.bytes_remaining == 90_000


def test_failed_verifier_reduces_family_value_and_success_increases_it():
    state = SchedulerState(Credits(1_000_000, 10_000, 100_000))
    scheduler = EvidenceCreditScheduler(state)
    action = Action("patch", ActionKind.REASON, bytes_cost=1, token_cost=1, time_cost_ms=1, prior_value=.5)
    scheduler.observe_verifier(action, passed=False)
    assert state.verifier_failures == 1
    assert state.family_values[ActionKind.REASON] == -.05
    scheduler.observe_verifier(action, passed=True)
    assert state.verifier_successes == 1
    assert state.family_values[ActionKind.REASON] == .05


def test_scheduler_stops_when_no_action_is_feasible():
    state = SchedulerState(Credits(bytes_remaining=0, tokens_remaining=0, time_remaining_ms=0))
    scheduler = EvidenceCreditScheduler(state)
    assert scheduler.choose([Action("x", ActionKind.RETRIEVE, bytes_cost=1)]).kind == ActionKind.STOP


def test_verifier_waits_until_a_patch_action_has_been_spent():
    state = SchedulerState(Credits(1_000_000, 10_000, 100_000))
    scheduler = EvidenceCreditScheduler(state)
    verify = Action("verify", ActionKind.VERIFY, token_cost=1, time_cost_ms=1, prior_value=10)
    patch = Action("patch", ActionKind.REASON, bytes_cost=1, token_cost=1, time_cost_ms=1, prior_value=.1)
    assert scheduler.choose([verify]).kind == ActionKind.STOP
    assert scheduler.choose([patch, verify]).action_id == "patch"


def test_patch_validation_is_available_before_expensive_tests():
    state = SchedulerState(Credits(1_000_000, 10_000, 100_000))
    scheduler = EvidenceCreditScheduler(state)
    patch = Action("patch", ActionKind.REASON, bytes_cost=1, token_cost=1, time_cost_ms=1, prior_value=.1)
    validate = Action("validate", ActionKind.VALIDATE, token_cost=1, time_cost_ms=1, prior_value=.2)
    verify = Action("verify", ActionKind.VERIFY, token_cost=1, time_cost_ms=1, prior_value=.2)
    assert scheduler.choose([patch]).action_id == "patch"
    assert scheduler.choose([validate, verify]).action_id == "validate"
