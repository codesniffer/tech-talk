# Agent Client Protocol

[TechTalk](../../) / [Large language models](../)

This series explores how applications exchange messages with AI agents. Read in order or jump directly to a topic.

## [Part 1 — Why Is the Report Off by $6,000? A Beginner’s Guide to ACP](01-bridge/README.md)

**13–15 min · Beginner**

- [Understand ACP messages](01-bridge/README.md#what-is-acp)
- [Compare direct ACP with a bridge](01-bridge/diagrams/compare.png)
- [Explore the bridge diagram](01-bridge/diagrams/architecture.png)
- [See how an engineer tests a fix](01-bridge/README.md#how-an-engineer-would-fix-the-bug)
- [Follow an ACP conversation](01-bridge/README.md#what-does-an-acp-conversation-look-like)

## [Part 2 — What Really Happens When You Talk to an AI Agent?](02-protocol/README.md)

**Advanced · 15–18 min · 8 figures**

Design one dashboard for Kiro CLI, Codex, and Claude Code. Follow the invoice investigation through 11 messages and discover why a phone approval can stall a working agent.

[Download the example trace](02-protocol/trace.jsonl) · [See the message sequence](02-protocol/diagrams/turn.png)

## [Part 3 — Build an ACP Bridge You Can Answer From Your Phone](03-hands-on/README.md)

**Hands-on · 30–45 minutes · Python 3.11+**

[Open the lab](03-hands-on/lab/README.md) to reproduce a stalled prompt, answer from a second screen and test conflicting approvals. A simulator runs without a provider account. A live-agent exercise is optional.
