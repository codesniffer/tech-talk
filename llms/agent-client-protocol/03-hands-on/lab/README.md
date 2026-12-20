# Part 3 · Build your own ACP bridge

**Lab plan** · The article and runnable files are upcoming.

[Part 1 · One trip, three screens](../../01-bridge/README.md) | [Part 2 · What Really Happens When You Talk to an AI Agent?](../../02-protocol/README.md) | [Series](../../README.md)

## The goal

Start an invoice investigation in a browser, answer a permission request on a second screen, and return to the result without submitting the job again.

## First run · No account required

Use Python, a simulated ACP agent and synthetic CSV files. The [Part 2 trace](../../02-protocol/trace.jsonl) will serve as the reference exchange.

1. Reproduce the stall with a timeout. Request 91 arrives while prompt 7 is pending.
2. Build the dispatcher. Return a permission decision before the prompt completes.
3. Add a local REST API and WebSocket updates. Show the tool, answer and final turn status separately in a web interface.
4. Open two browser tabs. Race two decisions, then disconnect and reconnect one tab. Verify only one reply reaches the agent.
5. Cancel a turn and verify that a late approval has no effect.

## Second run · Real agent

Connect an installed ACP-compatible coding agent using its supported login and configuration. Check capabilities and compare its actual messages with the simulation. Provider access and charges may apply. Use only the sample workspace.

## Phone exercise

Start on localhost. Extend the same exercise to a second device through an authenticated private connection. Keep the provider credentials on the host. Verify project access and test a stale approval after reconnecting.

## Final check

North invoice 1042 appears twice and West invoice 1042 appears once. Each row is worth $6,000. Confirm that the sample counts $12,000 and flags conflicting amounts for review.

The walkthrough will live one level above this folder. The code, sample files and tests will live here in `lab/`.
