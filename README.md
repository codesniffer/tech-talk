# TechTalk

How do AI tools work, and how can you check their answers? TechTalk explores these questions through everyday problems, diagrams, and software examples. Each series starts with the basics.

## Agent Client Protocol series

Maya plans a weekend in Dhaka. She switches from Claude Code to Codex to Kiro CLI without retyping anything, follows the messages behind each switch, runs the app herself, carries the chat to her phone, and finally looks inside the code.

New to ACP? Start with **[The Agent Client Protocol, Explained](llms/agent-client-protocol/acp-explained/README.md)**, one 20-minute guide to the whole protocol with code editors as the examples.

| Part | What you'll learn | Time |
| --- | --- | --- |
| **1. [Switch the agent](llms/agent-client-protocol/01-bridge/README.md)** | Why switching AIs means starting over, and how one app can work with any agent through ACP. No coding needed. | 8 min |
| **2. [What happens when you switch](llms/agent-client-protocol/02-protocol/README.md)** | The actual messages between the app and each agent, and why the next agent doesn't remember the chat. | 10 min |
| **3. [Lab: one app, three agents](llms/agent-client-protocol/03-hands-on/README.md)** | Run a trip planner, switch agents in one folder, and compare real Claude Code, Codex and Kiro CLI runs. | 30–45 min |
| **4. [Switch the screen](llms/agent-client-protocol/04-screens/README.md)** | Start on your laptop, pair your phone on the same Wi-Fi, and carry on from it. | 20–30 min |
| **5. [How it's built](llms/agent-client-protocol/05-design/README.md)** | The design of the lab: relay, sessions, shared folder, races, pairing and tests. | 15 min |

[Series index](llms/agent-client-protocol/) · [Open the lab](llms/agent-client-protocol/03-hands-on/lab/README.md) · [Inspect the 23-line trace](llms/agent-client-protocol/02-protocol/trace.jsonl) · [Browse all LLM series](llms/)

## Jump to a question

- [Why does switching AIs mean starting over?](llms/agent-client-protocol/01-bridge/README.md#maya-wants-a-second-opinion) · Part 1
- [What's the difference between a chat app and an agent?](llms/agent-client-protocol/01-bridge/README.md#from-chatting-to-doing) · Part 1
- [What else could I build with ACP?](llms/agent-client-protocol/01-bridge/README.md#what-else-could-you-build-with-acp) · Part 1
- [Can one agent review another agent's work?](llms/agent-client-protocol/01-bridge/README.md#one-agent-writes-another-reviews) · Part 1
- [What does the app send before any work starts?](llms/agent-client-protocol/02-protocol/README.md#three-steps-before-any-work) · Part 2
- [Why doesn't the next agent remember the chat?](llms/agent-client-protocol/02-protocol/README.md#what-happens-when-maya-switches) · Part 2
- [Do different agents send the same messages?](llms/agent-client-protocol/02-protocol/README.md#same-question-three-agents) · Part 2
- [How do I run the lab?](llms/agent-client-protocol/03-hands-on/README.md#start-the-lab) · Part 3
- [What did real agents do with the same folder?](llms/agent-client-protocol/03-hands-on/README.md#what-we-saw-with-real-agents) · Part 3
- [How do I pair my phone?](llms/agent-client-protocol/04-screens/README.md#pair-your-phone) · Part 4
- [Does it work with Claude Code or Codex on the phone?](llms/agent-client-protocol/04-screens/README.md#with-claude-code-or-codex) · Part 4
- [How does the relay stop two answers to one question?](llms/agent-client-protocol/05-design/README.md#races-and-stale-answers) · Part 5
- [What does this design leave out?](llms/agent-client-protocol/05-design/README.md#what-this-design-leaves-out) · Part 5

## Visual guide

1. [Like a travel adapter, for software](llms/agent-client-protocol/01-bridge/diagrams/04-one-language.png) · Part 1
2. [Switch the agent, keep the work](llms/agent-client-protocol/01-bridge/diagrams/05-switch.png) · Part 1
3. [One question, one turn](llms/agent-client-protocol/02-protocol/diagrams/03-turn.png) · Part 2
4. [Same question, three agents](llms/agent-client-protocol/02-protocol/diagrams/04-three-agents.png) · Part 2
5. [What runs when you start the lab](llms/agent-client-protocol/03-hands-on/diagrams/01-lab.png) · Part 3
6. [One chat, any screen](llms/agent-client-protocol/04-screens/diagrams/01-screens.png) · Part 4
7. [Pairing a phone in four steps](llms/agent-client-protocol/04-screens/diagrams/02-pairing.png) · Part 4
8. [Inside the relay](llms/agent-client-protocol/05-design/diagrams/02-relay.png) · Part 5

## How to navigate TechTalk

Each topic contains a set of series. Each series has a numbered reading list. Follow the links at the end of an article to return to its series or explore another topic.
