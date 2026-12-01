# Novelty audit — 2026-12-01

## Adjacent primary work

- [A-MAC](https://arxiv.org/abs/2603.04549) governs which memories enter an
  agent's persistent memory. It is not a host-native model/context allocation
  envelope.
- [AgentRM](https://arxiv.org/abs/2603.13110) describes OS-inspired agent
  scheduling, rate-limit admission, zombie cleanup, and context lifecycle
  management. Its scope is middleware/resource scheduling for agent systems,
  not a per-model/per-context floor learned from native allocation failures on
  a small local host.
- [inference-x admission decisions](https://github.com/coeusyk/inference-x/blob/main/docs/DECISIONS.md)
  use pre-dispatch context-length and KV-pool capacity checks. This is close
  in spirit, but does not document persisted physical/pagefile failure floors,
  probationary re-entry across tasks, or coupling to verifier repair.
- [Typed Holes](https://arxiv.org/abs/2409.00921) uses compiler/static-error
  feedback for iterative code correction. It does not address host memory
  admission, persisted allocation floors, or repair-call deferral.
- [Type-Constrained Code Generation](https://arxiv.org/abs/2504.09246) enforces
  formal constraints during decoding. It is complementary to our post-call
  admission and verifier controller.

## Current distinction

The prototype combines four decisions in one constrained-device workflow:

1. admit or defer a model/context pair using host-native observations;
2. fall back to a safer context before model invocation;
3. admit or defer verifier repair using current and learned headroom floors;
4. stop repeated semantic repair attempts when the failing-test identity
   stagnates.

The exact combination remains a novelty lead, not a verified world-first claim.
Any final claim must distinguish token/KV admission systems such as inference-x
from our empirical native-host floor learning and verifier-repair controller.
The next required evidence is a cross-task, cross-model evaluation showing that
the controller improves safe completion/deferral outcomes without excessive
false deferrals.
