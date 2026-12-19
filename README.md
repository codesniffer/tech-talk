# TechTalk

How do AI tools work, and how can you check their answers? TechTalk explores these questions through everyday problems, diagrams, and software examples. Each series starts with the basics.

## Agent Client Protocol series

[Part 1 · The $6,000 discrepancy](llms/agent-client-protocol/01-bridge/README.md) | [Part 2 · What Really Happens When You Talk to an AI Agent?](llms/agent-client-protocol/02-protocol/README.md) | [Part 3 · Build your own ACP bridge](llms/agent-client-protocol/03-hands-on/README.md)

Start with the reporting puzzle, then follow the protocol messages behind a phone approval. In Part 3, run the [Python lab](llms/agent-client-protocol/03-hands-on/lab/README.md) and answer the request from a second screen.

[Explore the eight figures in Part 2](llms/agent-client-protocol/02-protocol/README.md) · [Inspect the 11-message trace](llms/agent-client-protocol/02-protocol/trace.jsonl)

## Start here

### [Part 1 · Why Is the Report Off by $6,000? A Beginner’s Guide to ACP](llms/agent-client-protocol/01-bridge/README.md)

**13–15 min · 7 figures · No coding experience required**

A finance register and a project report disagree. Follow the investigation from a browser to a phone, see why the same problem comes up in flood monitoring, and learn how a developer catches the bug.

[Read the full article](llms/agent-client-protocol/01-bridge/README.md) · [Browse all LLM series](llms/) · [Agent Client Protocol reading order](llms/agent-client-protocol/)

## Jump to a question

- [What is the Agent Client Protocol?](llms/agent-client-protocol/01-bridge/README.md#what-is-acp)
- [Why do the invoice totals disagree?](llms/agent-client-protocol/01-bridge/README.md#which-invoice-belongs-in-the-report)
- [How does this apply to flood monitoring and project management?](llms/agent-client-protocol/01-bridge/README.md#what-changes-in-other-fields)
- [How would an engineer fix the bug?](llms/agent-client-protocol/01-bridge/README.md#how-an-engineer-would-fix-the-bug)
- [What does an ACP conversation look like?](llms/agent-client-protocol/01-bridge/README.md#what-does-an-acp-conversation-look-like)
- [How can I follow a task on my phone?](llms/agent-client-protocol/01-bridge/README.md#how-the-same-task-reaches-your-phone)
- [Where can the bridge run?](llms/agent-client-protocol/01-bridge/README.md#where-can-the-bridge-run)
- [Can I resume my session?](llms/agent-client-protocol/01-bridge/README.md#what-does-resume-really-mean)
- [Quick reference for ACP terms](llms/agent-client-protocol/01-bridge/README.md#a-quick-reference)

## Visual guide

1. [The $6,000 gap](llms/agent-client-protocol/01-bridge/diagrams/gap.png)
2. [From the client to the agent and cloud model](llms/agent-client-protocol/01-bridge/diagrams/roles.png)
3. [A conversation with a permission request](llms/agent-client-protocol/01-bridge/diagrams/approval.png)
4. [Which invoice is a duplicate?](llms/agent-client-protocol/01-bridge/diagrams/rows.png)
5. [Three ways to calculate the total](llms/agent-client-protocol/01-bridge/diagrams/test.png)
6. [Direct ACP and the optional bridge](llms/agent-client-protocol/01-bridge/diagrams/compare.png)
7. [Three devices, a team server, and cloud services](llms/agent-client-protocol/01-bridge/diagrams/architecture.png)

## How to navigate TechTalk

Each topic contains a set of series. Each series has a numbered reading list. Follow the links at the end of an article to return to its series or explore another topic.
