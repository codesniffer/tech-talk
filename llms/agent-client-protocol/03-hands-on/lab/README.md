# Part 3 · Lab outline

**Planned.** The walkthrough and runnable files will follow Part 2. This page describes the exercises.

[Part 1 · The $6,000 discrepancy](../../01-bridge/README.md) | [Part 2 · Inside ACP](../../02-protocol/README.md) | [Part 3 · Lab outline](../../03-hands-on/lab/README.md)

## Can you make a stalled client respond?

Use the [Part 2 trace](../../02-protocol/trace.jsonl) as a reference for a local client and a simulated agent. The planned exercise uses Python 3, synthetic invoice data, and two simulated screens. No cloud credentials or real financial records are needed.

| Exercise | Check your result |
| --- | --- |
| Reproduce the stall with a bounded timeout | Prompt 7 is pending when permission request 91 arrives. |
| Dispatch incoming requests while waiting | The agent receives a decision for 91 before it completes 7. |
| Rebuild the view from updates | One tool card appears and the text explains the $6,000 discrepancy. |
| Answer from two screens | Only one decision produces an outbound reply. |
| Cancel with a pending approval | The old approval cannot authorize a later request. |

The Part 3 article will sit one level above this folder. The exercises and tests will live here in `lab/`.
