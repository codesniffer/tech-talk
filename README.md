# TechTalk

How do AI tools work, and how can you check their answers? TechTalk explores these questions through everyday problems, diagrams, and software examples. Each series starts with the basics.

## Agent Client Protocol series

[Part 1 · One trip, three screens](llms/agent-client-protocol/01-bridge/README.md) | [Part 2 · What Really Happens When You Talk to an AI Agent?](llms/agent-client-protocol/02-protocol/README.md) | [Part 3 · Build your own ACP relay](llms/agent-client-protocol/03-hands-on/README.md) | [Part 4 · How the lab is built](llms/agent-client-protocol/04-design/README.md)

Start with a weekend trip to Dhaka, then follow the protocol messages behind a phone approval. In Part 3, run the [Python lab](llms/agent-client-protocol/03-hands-on/lab/README.md) and answer the request from a second screen.

[Explore the seven figures in Part 2](llms/agent-client-protocol/02-protocol/README.md) · [Inspect the 11-message trace](llms/agent-client-protocol/02-protocol/trace.jsonl)

## Start here

### [Part 1 · One Trip, Three Screens, Three Agents: A Beginner's Guide to ACP](llms/agent-client-protocol/01-bridge/README.md)

**11 min · 10 figures · No coding experience required**

Plan a weekend in Dhaka with an AI agent. See why an agent that acts needs shared message rules, how one conversation can follow you from laptop to phone, and how to switch agents from a list.

[Read the full article](llms/agent-client-protocol/01-bridge/README.md) · [Browse all LLM series](llms/) · [Agent Client Protocol reading order](llms/agent-client-protocol/)

## Jump to a question

- [What changes when the chat box gets hands?](llms/agent-client-protocol/01-bridge/README.md#what-if-the-assistant-had-hands)
- [Why does "May I save this?" need its own message?](llms/agent-client-protocol/01-bridge/README.md#the-moment-that-changes-everything)
- [Why do apps and agents need shared labels?](llms/agent-client-protocol/01-bridge/README.md#why-one-set-of-labels-matters)
- [What if an agent doesn't speak ACP yet?](llms/agent-client-protocol/01-bridge/README.md#what-if-an-agent-doesnt-speak-acp-yet)
- [Can I ask the same question to a different agent?](llms/agent-client-protocol/01-bridge/README.md#same-question-different-agent)
- [How can I follow a task on my phone?](llms/agent-client-protocol/01-bridge/README.md#one-trip-three-screens)
- [Where does the AI model live?](llms/agent-client-protocol/01-bridge/README.md#where-does-the-ai-model-live)
- [Why can an approval never arrive?](llms/agent-client-protocol/01-bridge/README.md#the-trap-waiting-in-part-2)
- [Quick reference for ACP terms](llms/agent-client-protocol/01-bridge/README.md#a-quick-glossary)

## Visual guide

1. [You are the courier](llms/agent-client-protocol/01-bridge/diagrams/01-courier.png)
2. [Who does what?](llms/agent-client-protocol/01-bridge/diagrams/02-roles.png)
3. [A question in the middle of the job](llms/agent-client-protocol/01-bridge/diagrams/03-approval.png)
4. [Nine ways to connect](llms/agent-client-protocol/01-bridge/diagrams/04-pairings.png)
5. [Like a travel adapter, for software](llms/agent-client-protocol/01-bridge/diagrams/05-socket-analogy.png)
6. [Pick the agent from a list](llms/agent-client-protocol/01-bridge/diagrams/06-dropdown.png)
7. [One trip across three screens](llms/agent-client-protocol/01-bridge/diagrams/07-journey.png)
8. [Who speaks ACP?](llms/agent-client-protocol/01-bridge/diagrams/08-who-speaks-acp.png)
9. [Two separate connections](llms/agent-client-protocol/01-bridge/diagrams/09-model-hop.png)
10. [The question that never arrives](llms/agent-client-protocol/01-bridge/diagrams/10-both-waiting.png)

## How to navigate TechTalk

Each topic contains a set of series. Each series has a numbered reading list. Follow the links at the end of an article to return to its series or explore another topic.
