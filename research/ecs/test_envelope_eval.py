from envelope_eval import Observation, evaluate, evaluate_global_floor


def test_replay_counts_prevention_and_false_positive_separately():
    seed = [
        Observation("q", 512, 1_000, 1_000, True),
        Observation("q", 1024, 500, 500, False),
    ]
    held_out = [
        Observation("q", 512, 1_000, 1_000, True),
        Observation("q", 512, 700, 1_000, True),
        Observation("q", 1024, 550, 550, False),
    ]
    result = evaluate(seed, held_out, margin=100)
    assert result["admitted_successes"] == 1
    assert result["false_positive_deferrals"] == 1
    assert result["prevented_failures"] == 1


def test_context_specific_envelope_avoids_global_false_positive():
    seed = [
        Observation("q", 4096, 3_000, 3_000, False),
        Observation("q", 512, 2_000, 2_000, True),
    ]
    held_out = [Observation("q", 512, 1_900, 1_900, True)]
    specific = evaluate(seed, held_out, margin=100)
    global_floor = evaluate_global_floor(seed, held_out, margin=100)
    assert specific["admitted_successes"] == 1
    assert global_floor["false_positive_deferrals"] == 1
