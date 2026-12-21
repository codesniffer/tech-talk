# One Trip, Three Screens, Three Agents: A Beginner's Guide to ACP

**Part 1 of 3** · [Part 1 · One trip, three screens](../01-bridge/README.md) | [Part 2 · What Really Happens When You Talk to an AI Agent?](../02-protocol/README.md) | [Part 3 · Build your own ACP relay](../03-hands-on/README.md)

**11 min · 10 figures · No coding experience required**

*You already use ChatGPT or Claude. This article explains what changes when the AI stops talking and starts doing, why that needs a shared set of rules, and why those rules let you start a job on your laptop, approve it from your phone, and pick a different AI to try again.*

## Maya wants a weekend in Dhaka, Bangladesh

Maya has three free days next month. She opens ChatGPT and types:

> Plan a weekend in Dhaka, Bangladesh. I like food, history and old neighborhoods.

The answer is good. It suggests a day in Old Dhaka with a visit to Lalbagh Fort, a stop for biryani, and an evening boat ride on the Buriganga river.

Now the real work starts. Maya copies the plan into her Notes app. She opens her calendar and types in the dates. She texts a friend the highlights. Then she remembers her saved places list, so she pastes that into the chat and asks for a revised plan. Then she copies the revision into Notes again.

<p align="center"><img src="diagrams/01-courier.png" width="620" alt="The chat assistant suggests a plan, and Maya copies it into Notes, Calendar and a text message."></p>

Look at who did the carrying. **The AI did the thinking, and Maya did the legwork.** She was the courier between the chat box and everything else.

## What if the assistant had hands?

Suppose the assistant could open Maya's saved-places file itself, check which days she's free, and write the plan into a file in her trips folder.

That is an **AI agent**. An agent is a chat model plus **tools**, which are small abilities like "read a file," "search the web," or "write a file." The model decides what to try. The agent program carries it out, shows the result to the model, and the model decides the next step.

Think of a travel agent versus a guidebook. A guidebook tells you what to do. A travel agent goes and does the booking. Programmers already use agents like this: [Kiro CLI](https://kiro.dev/docs/cli/), [Codex CLI](https://developers.openai.com/codex/cli) and [Claude Code](https://code.claude.com/docs/en/overview) can read a project, run its tests and edit its files. The same pattern works for trip planning.

An agent doesn't float in the air, though. Some program has to show Maya what it is doing. We'll call that program **the app** (the technical name is the *client*). Here is the cast:

<p align="center"><img src="diagrams/02-roles.png" width="620" alt="You, the app and the travel agent, connected by arrows."></p>

- **You** give instructions and make decisions.
- **The app** shows progress and asks you questions. It might be a terminal, a web page or a phone screen.
- **The agent** does the work and uses tools.
- Behind the agent sits a **cloud model**, the brain it consults for each next step. More on that later.

The line between the app and the agent is where ACP lives. We'll get to its name in a moment.

## The moment that changes everything

Maya types her request into the app. The agent starts. It reads her saved places and checks her calendar. All of that is quick.

Then it wants to **save the plan as a file in her trips folder.** That changes something on her computer. A careful agent should ask first.

In a plain chat window, the agent might just write:

> I'd like to save dhaka-plan.docx to your trips folder. Is that okay?

To Maya, that is clearly a question. To the app, it is a sentence like any other. The app can't tell that the agent has stopped and is waiting for a decision. It doesn't know which action Maya's "yes" would approve. If it tried to spot the word "okay," it could be fooled by "No further changes are okay to make."

What the app needs is a message that is **labeled** as a question, with the choices attached. The app then draws two buttons without reading any English.

<p align="center"><img src="diagrams/03-approval.png" width="620" alt="The app sends the request, the agent reports progress, asks to save the file, Maya allows it once, and the agent confirms."></p>

Look at the brown arrows in the middle. The agent sent a question while it was still working on Maya's request, and Maya's answer went back before the job finished. Normal chat doesn't work that way. In chat, you speak and the AI answers. Here, **either side can speak first.** Remember that, because Part 2 depends on it.

Progress updates are labeled too. "Reading saved places" becomes a spinner row. "Done" turns it into a check mark. An answer arriving in pieces fills the screen word by word.

## Why one set of labels matters

Maya uses Kiro CLI in her terminal. Her partner likes Codex. A colleague swears by Claude Code. Each tool comes with its own screen. Now suppose the team wants three ways to reach them: a terminal, a browser page and a phone.

Without a shared language, every screen needs custom code for every agent. That is 3 × 3 = 9 separate links, each with its own labels for "progress," "question" and "done." Adding a fourth agent means building three more.

<p align="center"><img src="diagrams/04-pairings.png" width="620" alt="Terminal, Browser and Phone each connected to Kiro CLI, Codex and Claude Code, nine links in total."></p>

The **Agent Client Protocol (ACP)** replaces that tangle with one shared set of labels and one order of conversation. A screen learns ACP once. An agent learns ACP once. Any screen then works with any agent. (The [ACP introduction](https://agentclientprotocol.com/get-started/introduction) describes the same goal.)

You've seen this idea before. A travel plug adapter does it for wall sockets. The [Language Server Protocol (LSP)](https://microsoft.github.io/language-server-protocol/) did it years earlier so any code editor could understand any programming language, and ACP's [own documentation](https://agentclientprotocol.com/get-started/introduction) compares itself to LSP. The project is backed by Zed and JetBrains.

<p align="center"><img src="diagrams/05-socket-analogy.png" width="620" alt="Left: a charger, a travel adapter and a wall socket. Right: a terminal app, ACP, and three agents. Claude Code and Codex are tagged &quot;via adapter&quot; and Kiro CLI &quot;built in&quot;."></p>

### What if an agent doesn't speak ACP yet?

Look at the tags under the three agents in the picture above. They show the difference.

Kiro CLI speaks ACP itself. Start it with `kiro-cli acp` and it is ready ([Kiro's ACP guide](https://kiro.dev/docs/cli/acp/)).

[Codex CLI](https://developers.openai.com/codex/cli) and [Claude Code](https://code.claude.com/docs/en/overview) were built with their own interfaces. For them, someone wrote a small **adapter**: a translator that speaks ACP to the app on one side and the agent's own language on the other. The [codex-acp](https://github.com/zed-industries/codex-acp) adapter serves Codex. The [claude-agent-acp](https://github.com/zed-industries/claude-agent-acp) adapter serves Claude Code. Both appear in ACP's [list of agents](https://agentclientprotocol.com/get-started/agents).

Be careful with the word: the travel adapter in the picture stands for ACP itself, while a software adapter is a smaller translator that lets one agent join. Maya's screen sends the same labeled messages in all three cases. Her app never needs to know whether a translator is in the middle. Each integration still has its own sign-in and settings, so "works with any agent" means the messages match, not that setup is identical.

A few facts keep this grounded:

- ACP was designed for code editors and coding agents. Part 2 adapts the same idea to a dashboard.
- In the standard setup, the app starts the agent as a **child program on the same computer**, and the two talk through a simple pipe.
- ACP's documentation says full support for remote agents is still a work in progress.

### For the curious: one real message

You don't need this to follow the story. Here is the "May I save this?" question as ACP writes it. The format is called JSON, and the `method` is the label.

```json
{
  "jsonrpc": "2.0",
  "id": 91,
  "method": "session/request_permission",
  "params": {
    "sessionId": "s-dhaka",
    "toolCall": { "toolCallId": "save-1", "title": "Save dhaka-plan.docx" },
    "options": [
      { "optionId": "allow-once",  "name": "Allow once", "kind": "allow_once" },
      { "optionId": "reject-once", "name": "Reject",     "kind": "reject_once" }
    ]
  }
}
```

The `id` of 91 is a ticket number. When Maya taps **Allow once**, the app sends this reply:

```json
{
  "jsonrpc": "2.0",
  "id": 91,
  "result": {
    "outcome": { "outcome": "selected", "optionId": "allow-once" }
  }
}
```

It carries the same `id`, 91, so the agent knows which question Maya answered. The `optionId` is the one the agent offered for the **Allow once** button. If she had tapped **Reject**, the reply would carry `"reject-once"` instead. Part 2 walks through a real exchange line by line.

## Same question, different agent

Once screens and agents share a language, you can build something Maya will like: a **dropdown**.

<p align="center"><img src="diagrams/06-dropdown.png" width="620" alt="A trip planner screen with an Agent dropdown listing Kiro CLI, Codex and Claude Code, a prompt, and a reply."></p>

Maya asks Kiro CLI for the Dhaka plan, then switches the dropdown to Codex and asks the same question. Then she tries Claude Code. The screen doesn't change. Only the worker behind it does.

This is also a good way to check an AI's answer. If three agents all recommend the same boat ride, that is a mild signal. If one of them recommends a restaurant the others don't mention, Maya can look it up. None of them can replace a quick check of opening hours on the official website.

One honest caveat: **switching agents starts a fresh conversation.** Codex doesn't know what Maya told Kiro. She either asks again, which is the point of the comparison, or pastes in a summary.

## One trip, three screens

The dropdown changes the agent. Maya also wants to change the screen: start at her desk, approve from her phone, and read the result on a bigger display. Here is how that should go.

<p align="center"><img src="diagrams/07-journey.png" width="620" alt="08:30 start in the terminal, 08:35 the laptop closes, 08:50 approve on the phone, 09:15 read the plan in the browser."></p>

At 08:30 she asks Kiro CLI to plan the weekend. At 08:35 she closes her laptop to head to the airport. At 08:50 her phone buzzes with the question about saving the file, and she taps **Allow once**. At 09:15 she opens the browser, reads the finished plan, and asks a follow-up in the same conversation.

Who made that possible? **Not ACP by itself.** ACP carries messages between one app and one agent. To follow Maya from laptop to phone to browser, someone has to run a small server that:

- keeps the agent and the conversation alive while the laptop sleeps,
- remembers which question is waiting,
- and lets each of Maya's screens find the same conversation after she signs in.

We'll call that server **the relay.** Think of a hotel front desk. Guests come and go, but the desk keeps your messages and hands them to you wherever you are. The relay does that for Maya's conversation. To the agent, it looks like the app, so it speaks ACP. To Maya's phone and browser, it looks like an ordinary website.

<p align="center"><img src="diagrams/08-who-speaks-acp.png" width="620" alt="Left: you use a desktop app that speaks ACP to the agent. Right: a browser or phone talks to a server relay, which speaks ACP to the agent."></p>

Compare the two columns. The link between the ACP client and the agent is the same in both. What changes is where the client runs. **You can use ACP without a relay.** You add one when you want to switch screens.

## Where does the AI model live?

Maya's agent has two separate conversations going on:

<p align="center"><img src="diagrams/09-model-hop.png" width="620" alt="Maya&#x27;s screen connects to the agent over ACP. The agent connects to the cloud model over the provider&#x27;s API, which is not ACP."></p>

ACP covers only the first connection. The second is the agent talking to the model provider over the internet. Two things follow.

1. **The brain can change without the screen noticing.** That's why the dropdown works.
2. **Data leaves in the second hop.** When the agent sends Maya's saved places to a cloud model, ACP isn't involved. For a weekend trip, that may be fine. For a work folder, check what the agent sends and what the provider keeps.

You may also hear about the **Model Context Protocol (MCP)**. It connects agents to *tools and data sources*, such as a flight-search service. ACP connects the screen to the agent. MCP connects the agent to its tools. They work together.

## The trap waiting in Part 2

The timeline earlier shows how the relay should work. Here is how it can fail.

1. Maya started the Dhaka plan on her laptop, through the **relay**. That is the small server that sits between her screens and the agent.
2. She closed the laptop and left for the airport. The agent kept working.
3. The agent reached its question: "May I save dhaka-plan.docx?"
4. That question should now appear on her phone with two buttons. It doesn't.

Nothing has crashed. Two programs are each waiting for the other:

- **The agent has paused.** It won't continue until Maya answers.
- **The relay is waiting for the agent to say "finished."** It was written to do one thing at a time: send Maya's request, then wait for the reply. It never looks up to notice the question, so it never passes it to her phone.

Think of a phone call where both people are silent, each waiting for the other to speak. The line is fine and nobody hung up. Nothing happens until one of them changes what it listens for.

If Maya opens the app on her phone, she sees only a "working on it" wheel, called a spinner, turning forever.

<p align="center"><img src="diagrams/10-both-waiting.png" width="620" alt="Maya&#x27;s phone, the relay and the agent. The relay sends the request, the agent asks to save the file, but the relay never passes the question on, so the phone stays silent."></p>

Part 2 follows that exact exchange message by message, finds the bug, and fixes it.

## Try it in five minutes

You can feel both problems with the chat tools you already use.

1. Open ChatGPT or Claude. Ask: *"Plan a weekend in Dhaka, Bangladesh. I like food, history and old neighborhoods."*
2. Open a second assistant and ask the same question.
3. Compare. Which places do they agree on? Which appear in only one?
4. Notice how much copying you did. Every time you moved text from one place to another, you were the courier.

Then imagine a version that read your saved places itself, wrote the plan to a file, and tapped your phone only when it needed permission. That version needs the labeled messages in this article.

## A quick glossary

| Term | In Maya's story |
| --- | --- |
| **Model (LLM)** | The brain that suggests what to do next |
| **Agent** | The worker that uses the model and tools: Kiro CLI, Codex, Claude Code |
| **Tool** | A small ability, such as reading a file or saving one |
| **App (client)** | The screen Maya uses: terminal, browser or phone |
| **ACP** | The shared labels and conversation rules between app and agent |
| **Session / turn** | One conversation / one request and everything that follows |
| **Relay** | A server that lets several screens share one conversation |
| **Adapter** | A translator for an agent that doesn't speak ACP natively |

## What to expect next

| Part | Question it answers |
| --- | --- |
| **1. This article** | Why does an AI that acts need shared rules? |
| **2. What really happens when you talk to an agent** | What are the actual messages? Why does the spinner never stop, and how is it fixed? How does approval from a phone work? |
| **3. [Build your own relay](../03-hands-on/README.md)** | Can I reproduce the stall and the fix, then connect a real agent? |

[Continue to Part 2 · What Really Happens When You Talk to an AI Agent?](../02-protocol/README.md)

---

*Sources: [ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) · [Model Context Protocol](https://modelcontextprotocol.io/)*
