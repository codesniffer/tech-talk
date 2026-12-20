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

**Intermediate · 12 min · 7 figures · Optional technical boxes**

Follow Maya's Dhaka trip plan through 11 messages. See why her phone stayed silent, how a relay fixes it, what happens when two screens answer the same question, and how switching agents works.

[Download the example trace](02-protocol/trace.jsonl) · [See the message sequence](02-protocol/diagrams/04-turn.png)

## [Part 3 — Build an ACP Relay You Can Answer From Your Phone](03-hands-on/README.md)

**Hands-on · 30–45 minutes · Python 3.11+**

[Open the lab](03-hands-on/lab/README.md) to reproduce the silent phone, answer from a second screen and test two screens answering at once. A simulator runs without a provider account. A live-agent exercise is optional.

## [Part 4 — How the ACP Lab Is Built](04-design/README.md)

**Design notes · 15 min · 4 figures**

The high-level and low-level design of the Part 3 lab: the desktop and phone browsers, the Python relay, the agents behind it and the files they write.

- [The lab at a glance](04-design/diagrams/01-system.png)
- [Inside the Python relay](04-design/diagrams/02-relay.png)
- [One turn with an approval](04-design/diagrams/03-turn.png)
- [Pairing a phone](04-design/diagrams/04-pairing.png)

