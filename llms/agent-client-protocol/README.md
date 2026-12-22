# Agent Client Protocol

[TechTalk](../../) / [Large language models](../)

This series explores how applications exchange messages with AI agents. Maya's Dhaka weekend runs through all five parts: switch the agent, see the messages, run the lab, switch the screen, and read the design. Read in order or jump directly to a topic.

## [The Agent Client Protocol, Explained](acp-explained/README.md)

**Complete guide · 20 min · 5 figures · A small client you can run**

One article on the whole protocol, with code editors as the examples: why ACP exists, where it sits next to MCP, the connection, session setup, a full turn with tool calls and permissions, switching agents, and extensions. Read it on its own, or before the five parts below.

- [Where ACP sits](acp-explained/README.md#where-acp-sits)
- [Try it in your editor](acp-explained/README.md#try-it-in-your-editor)
- [One turn](acp-explained/README.md#layer-3-one-turn)
- [Switching agents](acp-explained/README.md#switching-agents)
- [Run a client yourself](acp-explained/README.md#run-a-client-yourself)

## [Part 1 — One Trip, Three Agents: Switch Between Claude, ChatGPT and Kiro Without Starting Over](01-bridge/README.md)

**8 min · Beginner · 7 figures**

- [Switching AIs means starting over](01-bridge/README.md#maya-wants-a-second-opinion)
- [One app, a list of agents](01-bridge/README.md#one-app-a-list-of-agents)
- [Switch the agent, keep the work](01-bridge/README.md#switch-the-agent-keep-the-work)
- [What else could you build with ACP?](01-bridge/README.md#what-else-could-you-build-with-acp)
- [One agent writes, another reviews](01-bridge/README.md#one-agent-writes-another-reviews)

## [Part 2 — What Happens When You Switch Agents? The Messages Behind ACP](02-protocol/README.md)

**Intermediate · 10 min · 5 figures · Optional technical boxes**

Follow the messages between the trip planner and each agent: starting the agent, the three setup steps, one turn, and what happens when Maya switches from Claude Code to Codex. Includes real runs of Claude Code, Codex and Kiro CLI answering the same question.

- [The app starts the agent](02-protocol/README.md#the-app-starts-the-agent)
- [One question, one turn](02-protocol/README.md#one-question-one-turn)
- [Same question, three agents](02-protocol/README.md#same-question-three-agents)
- [What happens when Maya switches](02-protocol/README.md#what-happens-when-maya-switches)

[Download the example trace](02-protocol/trace.jsonl) · [See the message sequence](02-protocol/diagrams/03-turn.png)

## [Part 3 — Lab: One App, Three Agents, One Folder](03-hands-on/README.md)

**Hands-on · 30–45 minutes · Python 3.11+**

[Open the lab](03-hands-on/lab/README.md) to plan Maya's weekend with one agent, switch to another and see what carries over. A simulator runs without an AI account. The optional second half repeats the story with real Claude Code, Codex and Kiro CLI runs.

- [What runs when you start the lab](03-hands-on/README.md#what-runs-when-you-start-the-lab)
- [Switch to a second agent](03-hands-on/README.md#switch-to-a-second-agent)
- [What we saw with real agents](03-hands-on/README.md#what-we-saw-with-real-agents)

## [Part 4 — Switch the Screen: Start on Your Laptop, Carry On From Your Phone](04-screens/README.md)

**Hands-on · 20–30 minutes · Uses the Part 3 lab**

See where the chat really lives, pair a phone on the same Wi-Fi, and carry on from it. The walkthrough uses the simulator, with optional runs for Claude Code or Codex.

- [Where the chat lives](04-screens/README.md#where-the-chat-lives)
- [Pair your phone](04-screens/README.md#pair-your-phone)
- [With Claude Code or Codex](04-screens/README.md#with-claude-code-or-codex)

## [Part 5 — How the ACP Lab Is Built: Design Notes](05-design/README.md)

**Design notes · 15 min · 4 figures**

The high-level and low-level design of the lab: the laptop and phone browsers, the Python relay, the four agents behind it and the shared trip folder.

- [The lab at a glance](05-design/diagrams/01-system.png)
- [Inside the Python relay](05-design/diagrams/02-relay.png)
- [A turn where the agent asks](05-design/diagrams/03-turn.png)
- [Pairing a phone](05-design/diagrams/04-pairing.png)
