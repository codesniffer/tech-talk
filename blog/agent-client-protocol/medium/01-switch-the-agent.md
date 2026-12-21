# One Trip, Three Agents: Switch Between Claude, ChatGPT and Kiro Without Starting Over

*Part 1 of 5 in the Agent Client Protocol series. The full series, diagrams and runnable lab are [on GitHub](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md).*

*Have you ever pasted the same question into Claude, then into ChatGPT, and had to explain everything twice? This article shows how one app can work with many AI agents, so you can switch without starting over.*

## Maya wants a second opinion

Maya has a free weekend in Dhaka, Bangladesh. She asks Claude:

> Plan a weekend in Dhaka. I like food, history and old neighborhoods. Here are the places I've saved…

The plan is fine, but it has her crossing the city twice a day. She wants a second opinion, so she opens ChatGPT. ChatGPT knows nothing about her, so she pastes her saved places again, explains what she likes again, and adds what she didn't like about Claude's plan.

![Maya types her saved places, what she likes and what she didn't like into Claude, then into ChatGPT, and would do it again for the next AI.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/01-bridge/diagrams/01-retype.png)

Each assistant lives in its own app, with its own chat history, so Maya's information doesn't move with her. She has to carry it from app to app by hand.

## From chatting to doing

A chat app gives Maya text on a screen, and she copies that text into her notes or a document herself.

The companies behind these chat apps also make **agents**. An agent is an AI that can work on files on your computer: open them, read them and write new ones. This article uses three of them:

- **OpenAI, makers of ChatGPT**: [Codex](https://developers.openai.com/codex/cli)
- **Anthropic, makers of Claude**: [Claude Code](https://code.claude.com/docs/en/overview)
- **Amazon**: [Kiro CLI](https://kiro.dev/docs/cli/)

Maya makes a **Dhaka trip folder**, `C:\Trips\Dhaka`, and puts her saved places in it. An agent reads that file and writes the plan into the same folder as `dhaka-plan.docx`. The folder stays on her computer after the chat ends, so the next agent can open it too.

![Two small screens. Chat app: Maya asks to plan her weekend, gets a text reply, and copies and pastes it into her own notes. It only talks. Agent: the agent reads saved-places.txt from C:\Trips\Dhaka and writes dhaka-plan.docx there. It does the file work.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/01-bridge/diagrams/02-chat-vs-agent.png)

## One app, a list of agents

These agents were made for programmers, and each one runs in its own **terminal**, a text-only window where you type commands. Maya doesn't want to learn three of those. She wants one app with a list of agents to pick from.

![A trip planner app with an Agent dropdown open, listing Claude Code (selected), Codex and Kiro CLI. Maya asks to plan her weekend. Claude Code's reply has two arrows to the C:\Trips\Dhaka folder: it reads saved-places.txt and writes dhaka-plan.docx.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/01-bridge/diagrams/03-trip-planner.png)

Maya's trip planner is made up for this story, but real apps work the same way. Most of them today are code editors, such as [Zed](https://zed.dev/docs/ai/external-agents). In Part 3 you'll run a small trip planner yourself.

## One language, any agent

One app can work with agents from three different companies because the app and every agent follow the same rules for talking to each other. Those rules are called the **Agent Client Protocol (ACP)**.

ACP is an open standard. It lists the messages an app and an agent can send each other, and the order they go in. When Maya asks for a plan, the app passes her question to the agent in an ACP message. While the agent works, it sends back progress updates, such as "reading saved-places.txt", and pieces of its answer as it writes them. When it's finished, it sends a message that says so. Every agent uses the same messages, so the app shows them all the same way ([ACP introduction](https://agentclientprotocol.com/get-started/introduction)).

![Side by side. Travel: your charger plugs into a travel adapter, which fits sockets in the UK, the USA and Bangladesh. Software: the trip planner talks ACP, which fits agents from any company: Claude Code, Codex and Kiro CLI.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/01-bridge/diagrams/04-one-language.png)

Maya already knows this idea from packing for the trip. She doesn't buy a new charger for Bangladesh. She packs one travel adapter, and her charger fits the socket there. ACP works the same way: the app learns ACP once, and it fits any agent that speaks ACP.

## Switch the agent, keep the work

Here's Maya's weekend plan, made by three agents in turn:

1. She picks **Claude Code** and asks for a plan. It reads her saved places and writes `dhaka-plan.docx`.
2. The plan has too much walking, so she switches to **Codex** and types: "Read dhaka-plan.docx and cut the walking." Codex opens the same folder and rewrites the plan.
3. She switches to **Kiro CLI**: "Add an evening boat ride on the Buriganga." Kiro edits the latest plan.

![Claude Code, then Codex, then Kiro CLI each read and write the same Dhaka trip folder. The app and the files carry over. Each agent's chat memory starts fresh.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/01-bridge/diagrams/05-switch.png)

Maya typed her saved places only once. Here's what carries over when she switches, and what doesn't:

- **Carries over:** the app and the files in the folder, so the plan itself works as the shared memory.
- **Starts fresh:** each agent's chat. Codex doesn't see what Maya told Claude Code, only the files and what she types now.

Keep the important facts in files, and every agent can pick them up. Some ACP apps also hand the next agent a recap of the chat when you switch, for example [Coincide](https://coincide.dev).

## What else could you build with ACP?

Maya's trip planner is one app. ACP lets anyone build an app for their own kind of work and let people choose the agent. People have already built many, and ACP keeps a [full list](https://agentclientprotocol.com/get-started/clients). Here are six kinds, with one example each:

![Six kinds of app, for coding, writing, research, team chat, comparing agents and scheduled jobs, connect to ACP. One line leaves ACP and branches out to Claude Code, Codex and Kiro CLI, like a network.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/01-bridge/diagrams/06-ideas.png)

- **Coding:** ask an agent to fix or test code inside your editor, for example [Zed](https://zed.dev/docs/ai/external-agents).
- **Writing:** an agent edits your notes beside you, for example [Agent Client for Obsidian](https://github.com/RAIT-09/obsidian-agent-client).
- **Research:** ask questions about data in a notebook, for example [marimo](https://github.com/marimo-team/marimo).
- **Team chat:** message an agent from Slack or Telegram, for example [cc-connect](https://github.com/chenhg5/cc-connect).
- **Comparing:** give several agents the same task and keep the best result, for example [Alchemist Coder](https://github.com/Alekla0126/alchemist-coder).
- **Scheduled jobs:** run an agent every morning and post the result to Slack, for example [Kronos](https://github.com/Reqeique/Kronos).

### Ideas of your own

Maya's trip has a simple shape: she puts files in a folder, and the agent writes a new file from them. Many everyday jobs have the same shape:

- **Household budget**: The folder holds: Bills and receipts; The agent writes: A monthly budget
- **Study helper**: The folder holds: Lecture notes; The agent writes: Practice questions
- **Meal planner**: The folder holds: A list of what's in the kitchen; The agent writes: A week of meals and a shopping list
- **Job hunting**: The folder holds: Your CV and a job post; The agent writes: A cover letter

### One agent writes, another reviews

An app can also use two agents at once and give each one a different job. Agents from different companies run on different AI models, so they tend to catch different mistakes. Here is how Maya's trip could use that:

1. Claude Code writes `dhaka-plan.docx`.
2. Codex reads the plan and her saved places, then writes `review.txt` with anything it finds, such as a place she saved that the plan leaves out, or a day that is too full.
3. Claude Code reads the review and fixes the plan.

![Three steps over the C:\Trips\Dhaka folder. 1: Claude Code writes dhaka-plan.docx. 2: Codex reads the plan and writes review.txt. 3: Claude Code reads the review and fixes the plan.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/01-bridge/diagrams/07-writer-reviewer.png)

Maya reads the plan only after it has been checked. The same pattern works for other jobs:

- **Code**: One agent writes: A new feature and its tests; Another agent checks: Bugs and missing tests
- **Report**: One agent writes: The first draft; Another agent checks: Facts and unclear sentences
- **Cover letter**: One agent writes: The letter; Another agent checks: Whether it matches the job post

Some ACP apps already let agents hand work to each other, for example [Acpira](https://acpira.com).

One warning applies to every idea in this section: agents can change and delete files, so give them a copy of the folder and check what they wrote.

## Try it in five minutes

You can see the problem this article solves with the chat apps you already use:

1. Ask Claude: *"Plan a weekend in Dhaka, Bangladesh. I like food, history and old neighborhoods."*
2. Open ChatGPT and tell it what you didn't like about Claude's plan.
3. Notice how much you have to paste before ChatGPT understands.

A shared folder and one ACP app remove that pasting. In Part 3 you'll try it yourself, switching between real agents in one folder.

## For the curious

- **Some agents need a translator.** Kiro CLI speaks ACP itself ([Kiro's ACP guide](https://kiro.dev/docs/cli/acp/)). Codex and Claude Code use small open-source translators, [codex-acp](https://github.com/zed-industries/codex-acp) and [claude-agent-acp](https://github.com/zed-industries/claude-agent-acp), and the app can't tell the difference.
- **The AI model is a separate step.** The agent sends your request to its maker's AI model over the internet, and ACP covers only the app-to-agent part. Anything the agent reads, such as your saved places, may be sent to that model.
- **ACP and MCP.** The [Model Context Protocol](https://modelcontextprotocol.io/) connects an agent to tools and data, like a flight search, while ACP connects an app to an agent. The two work together.
- **Where it came from.** The Zed editor team started ACP, and JetBrains supports it. It began with code editors, which is why most ACP apps today are for coding.

## A quick glossary

- **Agent**: An AI that works on files: Claude Code, Codex, Kiro CLI
- **App**: Where Maya types and reads: her trip planner
- **ACP**: The shared rules between any app and any agent
- **Folder**: Where her saved places and plan live, open to every agent

## What's next

- **1. This article**: How can one app switch between agents?
- **2. [What happens when you switch](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/README.md)**: What does the app actually say to the agent, and why doesn't the next agent remember?
- **3. [Lab: one app, three agents](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/README.md)**: Can I try it with real agents?
- **4. [Switch the screen](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md)**: Can I start on my laptop and carry on from my phone?
- **5. How it's built**: How is the lab designed?

---

*Sources: [ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [ACP apps](https://agentclientprotocol.com/get-started/clients) · [ACP agents](https://agentclientprotocol.com/get-started/agents) · [Model Context Protocol](https://modelcontextprotocol.io/)*

---

*Originally published on GitHub as part of [TechTalk](https://github.com/codesniffer/tech-talk). Read the [whole series](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md) or [run the lab](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md) yourself.*
