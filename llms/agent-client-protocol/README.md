# Agent Client Protocol

[TechTalk](../../) / [Large language models](../)

This series explores how applications exchange messages with AI agents. Read in order or jump directly to a topic.

## [Part 1 — One Trip, Three Screens, Three Agents: A Beginner's Guide to ACP](01-bridge/README.md)

**11 min · Beginner · 10 figures**

- [Why an AI that acts needs shared rules](01-bridge/README.md#the-moment-that-changes-everything)
- [Like a travel adapter, for software](01-bridge/diagrams/05-socket-analogy.png)
- [Pick the agent from a list](01-bridge/diagrams/06-dropdown.png)
- [One trip across three screens](01-bridge/README.md#one-trip-three-screens)
- [The question that never arrives](01-bridge/diagrams/10-both-waiting.png)

## [Part 2 — What Really Happens When You Talk to an AI Agent?](02-protocol/README.md)

**Advanced · 15–18 min · 8 figures**

Design one dashboard for Kiro CLI, Codex, and Claude Code. Follow the invoice investigation through 11 messages and discover why a phone approval can stall a working agent.

[Download the example trace](02-protocol/trace.jsonl) · [See the message sequence](02-protocol/diagrams/turn.png)

## [Part 3 — Build an ACP Bridge You Can Answer From Your Phone](03-hands-on/README.md)

**Hands-on · 30–45 minutes · Python 3.11+**

[Open the lab](03-hands-on/lab/README.md) to reproduce a stalled prompt, answer from a second screen and test conflicting approvals. A simulator runs without a provider account. A live-agent exercise is optional.
