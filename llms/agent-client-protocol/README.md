# Agent Client Protocol

[TechTalk](../../) / [Large language models](../)

This series explores how applications exchange messages with AI agents. Read in order or jump directly to a topic.

## [Part 1 — Why Is the Report Off by $6,000? A Beginner’s Guide to ACP](01-bridge/README.md)

**13–15 min · Beginner**

- [Understand ACP messages](01-bridge/README.md#what-is-acp)
- [Explore the bridge diagram](01-bridge/diagrams/architecture.png)
- [See how an engineer tests a fix](01-bridge/README.md#how-an-engineer-would-fix-the-bug)
- [Read a sample ACP request](01-bridge/README.md#what-one-acp-message-looks-like)

## [Part 2 — Inside ACP](02-protocol/README.md)

**Advanced · Protocol walkthrough**

Debug a stalled permission request. Follow the messages from initialization through a completed turn, then handle cancellation, competing decisions, and reconnects.

[Download the example trace](02-protocol/trace.jsonl) · [See the message sequence](02-protocol/diagrams/turn.png)

## [Part 3 — A hands-on ACP lab](03-hands-on/lab/README.md)

**Planned** · Reproduce the stall and test your fix with the Part 2 trace. The lab outline is available now.
