# The Agent Client Protocol, Explained

**A complete guide** in the [Agent Client Protocol series](../README.md) · 20 min · 5 diagrams · 8 screenshots · A small client you can run

You're in your editor. You ask an AI agent to write a test. It reads your file, drafts the code, asks permission, writes it, runs the suite — all without leaving the window. Then a thought: *what if a different agent would write it better?* You switch agents, ask the same question, and compare side by side. No copy-pasting, no new windows, no lost context.

That seamless switch works because both agents speak the same protocol: **ACP**, the Agent Client Protocol.

This guide tells the story of ACP in three acts. **Part I** explains the idea — no code, no jargon, just the problem and the solution. **Part II** opens the hood and traces the actual messages between an editor and an agent. **Part III** puts a client in your hands. Start anywhere, stop when you have what you need. Every section includes screenshots and annotated examples, so you can follow the full story even from your phone.

---

# Part I — The Idea

*For anyone who uses AI coding agents, or is curious about them.*

## Why we needed another protocol

Your editor already speaks a protocol you've probably never thought about: the [Language Server Protocol (LSP)](https://microsoft.github.io/language-server-protocol/).

Every time your editor completes a function name, underlines a type error, or jumps to a definition, it's talking to a **language server** — a small program that understands one language deeply. [Pyright](https://github.com/microsoft/pyright) understands Python. [Eclipse JDT LS](https://github.com/eclipse-jdtls/eclipse.jdt.ls) understands Java. [clangd](https://clangd.llvm.org/) understands C++.

Before LSP existed, every editor had to build its own integration for every language. Ten editors and ten languages meant a hundred integrations — most of them half-baked. LSP fixed this by defining one shared conversation. Each language ships one server. Each editor learns LSP once. Suddenly every editor works well with every language.

AI agents have the same problem today. An agent reads your files, proposes edits, runs commands, and asks for your approval. You want all of that inside your editor — diffs in the diff view, terminal output in the terminal, permission prompts where you expect them. But without a standard, every editor has to build a custom integration for every agent. Three editors and three agents already means nine integrations, and both numbers are growing fast.

**ACP is the LSP for AI agents.** Each agent implements the protocol once. Each editor implements it once. Any editor can now run any agent.

<p align="center"><img src="diagrams/01-n-by-m.png" width="560" alt="Two panels. Without ACP: three editors (Zed, JetBrains, Neovim) each connect to three agents (Claude Code, Gemini CLI, Kiro CLI) with crossing lines — nine custom integrations. With ACP: each editor and each agent connects once to a central ACP bar."></p>

| | LSP | ACP |
| --- | --- | --- |
| Connects | Editor ↔ language server | Editor ↔ AI agent |
| Examples | Pyright, JDT LS, clangd | Claude Code, Gemini CLI, Kiro CLI |
| Gives you | Completions, errors, go-to-definition | Plans, edits, commands, answers |
| Runs as | A child process of the editor | A child process of the editor |
| Messages | JSON-RPC | JSON-RPC |

[Zed](https://zed.dev/docs/ai/external-agents) introduced ACP. [JetBrains](https://www.jetbrains.com/help/ai-assistant/acp.html) adopted it. The [official registry](https://agentclientprotocol.com/get-started/registry) now lists over 20 editors and more than 50 agents.

## Where ACP sits

Before going deeper, it helps to see the big picture: what talks to what, and what stays out of the conversation.

<p align="center"><img src="diagrams/02-where-acp-sits.png" width="560" alt="An editor box and an agent box joined by a mint ACP box: JSON-RPC 2.0 over stdio, agent is a child process. Below the editor is the project folder. Below the agent are its AI model (with its own sign-in) and MCP servers for tools and data."></p>

Three things to notice:

**ACP doesn't carry model traffic.** The agent calls its AI model directly, using its own credentials. Your editor never sees an API key, and the protocol carries no prompts to the LLM — only the structured results the agent produces.

**ACP isn't MCP.** You may have heard of the [Model Context Protocol](https://modelcontextprotocol.io/). MCP connects an agent to external tools and data sources — databases, APIs, file systems. ACP connects the agent to your editor. They work together: your editor can tell the agent which MCP servers to use, and the agent uses MCP to talk to those tools while using ACP to talk back to you.

**The editor owns the screen.** How diffs, plans, and permission prompts look is entirely up to the editor. The agent reports *what happened*; the editor decides *how to present it*.

## What an ACP app looks like

To make this concrete, let's look at a real application built on ACP: a trip planner. It's a simple chat app with a dropdown to pick an agent. You type a request ("Plan my weekend"), and the agent reads files, makes tool calls, and writes results — all through ACP.

<p align="center"><img src="../01-bridge/diagrams/03-trip-planner.png" width="520" alt="A trip planner app with an Agent dropdown showing three options: Claude Code, Codex, and Kiro CLI. The user typed 'Plan my weekend.' The agent reads saved-places.txt from the Dhaka trip folder and writes dhaka-plan.docx back to it. Caption: Pick any agent. It works on the same folder."></p>

The dropdown is the key. Because every agent in the list speaks ACP, the app doesn't need separate code for each one. It sends the same `initialize`, `session/new`, and `session/prompt` messages to whichever agent you pick. The agent does the rest.

Here's what it looks like when you actually use it. This is the lab's simulator agent — a Python script that mimics ACP behavior without calling a real AI model. You ask it to swap days in a weekend plan, and it reads the file, makes the change, and writes it back:

<p align="center"><img src="../03-hands-on/images/sim-swap.png" width="560" alt="The lab's browser UI showing the Simulator agent. The user asked 'What did I ask you before?' The agent replied 'This is a new conversation, so I have no earlier messages. I don't know what you asked other agents. I can read the files in the folder.' Then the user asked to swap day 2 and day 3 in the plan. The agent shows the updated itinerary and a tool call summary: Read dhaka-plan.docx, Write dhaka-plan.docx. The left sidebar shows sessions, and the bottom-left shows the shared trip folder with dhaka-plan.docx and saved-places.csv."></p>

Notice the bottom of the chat: **"2 tool calls in this turn" — Read dhaka-plan.docx, Write dhaka-plan.docx.** Those are ACP tool calls. The agent asked to read a file, got the contents, modified them, asked to write the file back, and the app showed the result. That's a full ACP turn, rendered as a simple chat.

Also notice what happened when the user asked *"What did I ask you before?"* — the agent said **"This is a new conversation, so I have no earlier messages."** That's ACP's design: each session starts fresh. The agent doesn't inherit chat history from a previous session.

## Switching agents: the real payoff

Here's where ACP delivers. You close the simulator chat, pick Claude Code from the dropdown, and ask the same question. Claude Code works in the same trip folder, reads the same `dhaka-plan.docx`, and gives its own answer — with 8 tool calls, including writing a Python script to generate the plan:

<p align="center"><img src="../03-hands-on/images/claude.png" width="560" alt="Claude Code answering in the lab. The left sidebar shows four sessions — Simulator, Claude Code, Codex, and Kiro CLI — all asking 'What did I ask you before?' Claude Code made 8 tool calls including ls, Read saved-places.csv, python3 commands, and file writes. The status bar shows 'Claude Agent 0.118.0 · session 50db1c5a...'"></p>

Switch again to Codex. Same question, same folder, different approach — Codex replaced walking activities with rickshaw transport and ran 8 tool calls of its own:

<p align="center"><img src="../03-hands-on/images/codex.png" width="560" alt="Codex answering in the lab. It made 8 tool calls, mostly python3 scripts. It updated dhaka-plan.docx, replacing walking references with rickshaw and car transport. The status bar shows 'Codex 2.16.1 · session 01a29902...'"></p>

Switch once more to Kiro CLI. It added an evening boat ride to Day 1 with 4 tool calls, including backing up the original file first:

<p align="center"><img src="../03-hands-on/images/kiro.png" width="560" alt="Kiro CLI answering in the lab. It made 4 tool calls: list workspace files, read the plan, back up the file, and insert the evening boat ride. The status bar shows 'Kiro CLI · session sess_b88bcfd6...'"></p>

Look at the left sidebar in that last screenshot. Four sessions are stacked up: Simulator, Claude Code, Codex, Kiro CLI. Each one is a separate ACP session, running a separate agent process, but all four share the same trip folder. That's the whole point.

<p align="center"><img src="../01-bridge/diagrams/05-switch.png" width="520" alt="Three numbered agents — Claude Code writes the plan, Codex says 'less walking', Kiro CLI says 'add a boat ride'. All three read and write the same Dhaka trip folder containing saved-places.txt and dhaka-plan.docx. Caption: Carries over: the app and the files. Starts fresh: each agent's chat memory."></p>

**What carries over:** The project folder. Every agent works in the same directory and sees the files the previous agent wrote.

**What doesn't:** The conversation. ACP has no message to hand off a chat transcript between agents. Each new agent starts with a blank slate — it knows only the files and whatever you tell it next. That's why keeping context in the project (a plan file, a test, a code comment) matters: it's visible to every agent that follows.

## It works on your phone, too

The same ACP session can be accessed from a phone. The lab supports pairing a mobile browser — you scan a QR code, and the phone becomes a second screen for the same session. Here's Claude Code running on a phone:

<p align="center"><img src="../04-screens/images/phone-claude-running.png" width="280" alt="Claude Code running on a phone. The status bar says 'Claude Code Running'. The user asked to read dhaka-plan.docx and add one food stop to each day. Two tool calls are shown: ls and python3. Claude says 'I'll look at the file first.'"></p>

And here's the simulator on a phone after switching agents — the same "swap day 2 and day 3" conversation from the laptop, now continuing on mobile:

<p align="center"><img src="../04-screens/images/phone-swap.png" width="280" alt="Simulator running on a phone. The user asked to swap day 2 and day 3. The agent shows the updated 3-day itinerary, then '2 tool calls in this turn: Read dhaka-plan.docx, Write dhaka-plan.docx.' At the bottom: Simulator 2.0 · session sim-5c84f206."></p>

ACP doesn't define how the UI looks — just the messages. The same protocol that powered the desktop chat app above also powers this phone view. That's the editor-owns-the-screen principle at work.

That's Part I. You've seen the idea, the app, the screenshots, and the agent-switching workflow. If you're a user who wants to understand what's happening when you switch agents, you have the full picture. The next part opens the protocol and traces the actual messages.

---

# Part II — The Protocol

*For developers who want to understand how ACP works, message by message.*

This part traces a single request through the protocol. Imagine you have a TypeScript project open in an editor that supports ACP. An agent — Kiro CLI — is connected. You open `src/date.ts` and type:

> Add a test for `parseDate`.

We'll follow every message, from the moment the agent starts to the moment it finishes.

## The connection

When you start a thread, the editor launches the agent's command (`kiro-cli acp`) as a child process. They communicate through standard I/O.

- The editor writes messages to the agent's **stdin**.
- The agent writes messages to its **stdout**.
- Each message is one line of [JSON-RPC 2.0](https://www.jsonrpc.org/specification).
- The agent uses **stderr** for logs — never stdout.

JSON-RPC defines three kinds of message:

| Kind | Has an `id`? | Example |
| --- | --- | --- |
| **Request** | Yes — expects a reply | "Start a session" |
| **Response** | Same `id` as the request | "Here's the session ID" |
| **Notification** | No — fire and forget | "I'm reading `date.ts` now" |

Both sides send requests. The editor asks the agent to do work. The agent asks the editor for help — to read a file, show a permission prompt, or run a command.

<details>
<summary><strong>Under the hood — a request, a notification, and a response</strong></summary>

```json
→ {"jsonrpc":"2.0","id":3,"method":"session/prompt","params":{"sessionId":"sess_7f3a","prompt":[{"type":"text","text":"Add a test for parseDate"}]}}
← {"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"sess_7f3a","update":{"sessionUpdate":"agent_message_chunk","content":{"type":"text","text":"I'll read "}}}}
← {"jsonrpc":"2.0","id":3,"result":{"stopReason":"end_turn"}}
```

The arrow `→` means editor-to-agent; `←` means agent-to-editor. The middle line has no `id`, so it's a notification. The last line carries `id` 3, answering the request on the first line.

</details>

Stdio is the standard transport today. An [HTTP transport](https://agentclientprotocol.com/protocol/v1/transports) for remote agents is being specified.

## Setting up a session

The agent process is running. Before any real work, both sides agree on the basics. This happens in three steps.

<p align="center"><img src="diagrams/03-lifecycle.png" width="560" alt="Five numbered steps. 1 Launch: the editor starts the agent as a child process. 2 initialize: agree on a version, swap capabilities. 3 authenticate: only if the agent lists auth methods. 4 session/new: open a chat in the project folder. 5 session/prompt: one per message, each one is a turn."></p>

### Step 1: `initialize` — the capability handshake

Both sides declare their protocol version and their **capabilities**: what they can do and what they accept.

The editor might say: *"I can read and write files for you (`fs`), and I can run commands in my terminal (`terminal`)."* The agent might reply: *"I accept images in prompts, and I can reload old conversations (`loadSession`)."*

Any capability that isn't listed is off the table. This makes the protocol safely extensible — old editors and old agents ignore features they don't know about, and nothing breaks.

### Step 2: `authenticate` — sign-in (usually skipped)

This runs only if the agent needs it. Most agents reuse credentials from their own CLI, so the step is typically a no-op.

### Step 3: `session/new` — opening a conversation

The editor sends two things:

- **`cwd`** — the project folder (`~/code/my-app` in our example).
- **`mcpServers`** — which MCP tool servers the agent should connect to.

The agent replies with a **`sessionId`**. Every message in this conversation carries that ID. A single agent process can hold multiple sessions — that's how your editor shows several threads without launching extra processes.

<details>
<summary><strong>Under the hood — initialize and session/new</strong></summary>

```json
→ {"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":1,
     "clientCapabilities":{"fs":{"readTextFile":true,"writeTextFile":true},"terminal":true},
     "clientInfo":{"name":"my-editor","version":"1.0.0"}}}
← {"jsonrpc":"2.0","id":0,"result":{"protocolVersion":1,
     "agentCapabilities":{"loadSession":true,"promptCapabilities":{"image":true,"embeddedContext":true}},
     "agentInfo":{"name":"kiro-cli","version":"1.0.0"},"authMethods":[]}}
→ {"jsonrpc":"2.0","id":1,"method":"session/new","params":{"cwd":"/home/me/code/my-app","mcpServers":[]}}
← {"jsonrpc":"2.0","id":1,"result":{"sessionId":"sess_7f3a"}}
```

Each message is one line on the wire. They're wrapped here to fit the page.

</details>

## A turn: watching the agent work

The session is open. You send your message. What follows is a **turn** — it starts with your prompt and ends when the agent says it's done.

Here's the full sequence for "Add a test for `parseDate`":

<p align="center"><img src="diagrams/04-turn-in-editor.png" width="560" alt="A sequence diagram between Editor and Agent showing the full turn: prompt, plan, file read, proposed edit, permission request, file write, terminal command, streaming reply, and stop reason."></p>

Walk through it step by step:

1. **The prompt.** `session/prompt` carries your text. Because `src/date.ts` is open, the editor attaches it automatically.

2. **The plan.** The agent sends back a checklist of steps. The editor renders it in the sidebar and ticks items off as they complete.

3. **Reading through the editor.** The agent needs `date.ts`. Because the editor advertised `fs`, the agent asks the *editor* for the file — not the disk. This means the agent sees your unsaved edits: the buffer, not the last save.

4. **A proposed edit.** The agent sends a tool call with kind `edit`, carrying a **diff** that creates `date.test.ts`. The editor renders it in a diff view so you can review before anything is written.

5. **Permission.** Before writing, the agent sends `session/request_permission`. The editor shows "Allow once" and "Reject." Your choice goes back to the agent.

6. **Writing and running.** With permission granted, the editor writes the file. Then the agent asks the editor to run `npm test` in its terminal — you watch the output in real time.

7. **The streaming reply.** The agent's explanation arrives as small **chunks**, so text appears progressively.

8. **The end.** The final response to `session/prompt` carries only a **stop reason** — no content. Everything you saw during the turn arrived earlier as `session/update` notifications. The editor must collect and display those updates as they arrive.

### Seeing the messages live

The lab has an **Inspect ACP** button that opens a message log. Here's what it looks like after a turn — every message between the app and the agent, in order:

<p align="center"><img src="../03-hands-on/images/sim-acp.png" width="560" alt="The ACP message log inspector in the lab. It shows the full message sequence: → initialize #1, ← response #1, → session/new #2, ← response #2, → session/prompt #7, ← session/update · agent_message_chunk, ← response #7, → session/prompt #8, ← session/update · tool_call, ← session/update · tool_call_update, ← session/update · tool_call, ← session/update · tool_call_update, ← session/update · agent_message_chunk (5 times), ← response #8. A 'Tool details' expander is at the bottom."></p>

Read it top to bottom: `initialize`, `session/new`, then two prompt turns. The second turn shows the pattern from our sequence diagram: the agent sends `tool_call` and `tool_call_update` notifications (reading and writing files), then streams `agent_message_chunk` notifications (the reply text), and finally the response closes the turn. This is the protocol in action — no abstraction, just the real messages.

### Update types

Every progress report is a `session/update` notification. The `sessionUpdate` field tells the editor what it's looking at:

| `sessionUpdate` | What the editor shows |
| --- | --- |
| `agent_message_chunk` | The agent's reply, streaming in piece by piece |
| `agent_thought_chunk` | The agent's reasoning (usually collapsed) |
| `plan` | A checklist of steps with current status |
| `tool_call` / `tool_call_update` | A step with its status, output, diff, or terminal view |
| `available_commands_update` | Slash commands the agent offers, like `/review` |
| `current_mode_update` | The agent's current mode, like "ask" or "code" |

### How a turn ends

| Stop reason | What happened |
| --- | --- |
| `end_turn` | The agent finished normally |
| `max_tokens` | The model hit its output limit |
| `max_turn_requests` | Too many model calls in one turn |
| `refusal` | The agent declined to continue |
| `cancelled` | You pressed Stop |

Pressing **Stop** sends a `session/cancel` notification. The editor also answers any pending permission prompt with `cancelled`. The agent wraps up and ends the turn cleanly.

<details>
<summary><strong>Under the hood — a file read, an edit, and a permission request</strong></summary>

```json
← {"jsonrpc":"2.0","id":7,"method":"fs/read_text_file","params":{"sessionId":"sess_7f3a","path":"/home/me/code/my-app/src/date.ts"}}
→ {"jsonrpc":"2.0","id":7,"result":{"content":"export function parseDate(s: string) { … }"}}
← {"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"sess_7f3a","update":{
     "sessionUpdate":"tool_call","toolCallId":"call_2","title":"Create src/date.test.ts","kind":"edit","status":"pending",
     "content":[{"type":"diff","path":"/home/me/code/my-app/src/date.test.ts","oldText":null,"newText":"test('parses ISO dates', …)"}]}}}
← {"jsonrpc":"2.0","id":8,"method":"session/request_permission","params":{"sessionId":"sess_7f3a",
     "toolCall":{"toolCallId":"call_2"},
     "options":[{"optionId":"allow","name":"Allow once","kind":"allow_once"},
                {"optionId":"reject","name":"Reject","kind":"reject_once"}]}}
→ {"jsonrpc":"2.0","id":8,"result":{"outcome":{"outcome":"selected","optionId":"allow"}}}
```

`oldText` is `null` because the file is new. Other options include `allow_always` and `reject_always`. All paths in ACP are absolute.

</details>

## Who's really in control?

The turn above showed three moments where the editor — not the agent — was in charge:

- **Permissions.** The agent asked; the editor decided how to present the prompt and relayed your answer.
- **Files.** Because the editor offered `fs`, it mediated every read and write, giving you visibility into everything the agent touches.
- **Terminals.** Because the editor offered `terminal`, `npm test` ran in a terminal you could watch.

There's a caveat. The agent runs with your user account. It *can* read files and run commands on its own, bypassing the editor entirely. The protocol makes it *easy* to go through the editor, but it doesn't *enforce* it. So use agents you trust, and keep sensitive files out of folders they work in.

## Modes, commands, and extensions

A few more features appear in everyday use:

**Modes.** Agents can offer operating modes — "ask" for questions, "code" for implementation. The editor shows a selector and switches with `session/set_mode`.

**Slash commands.** Agents can register commands like `/review` or `/explain`. The editor auto-completes them as you type.

**Rich content.** Prompts can include text, images, audio, and file attachments. What the agent accepts is declared during `initialize`.

**Extensions.** Either side can introduce custom messages. Their names start with an underscore, and extra fields go under `_meta`. Kiro CLI, for instance, sends 27 proprietary messages like `_kiro/mcp/status`. Editors that don't recognize them simply ignore them — the protocol keeps working.

**Resuming conversations.** To reopen an old chat with the same agent, the editor sends `session/load`. The agent (if it supports `loadSession`) replays the conversation as updates, and the editor reconstructs the UI.

The [full method list](https://agentclientprotocol.com/protocol/v1/overview) covers more optional features. Each one is gated by a capability declaration, so nothing breaks if one side doesn't support it.

That's Part II. You now know every message in the protocol's core flow — and you've seen them in the inspector. The next part shows you how the lab is wired together and how to build your own client.

---

# Part III — Build With It

*For engineers who want to run the protocol, build a client, or integrate an agent.*

## How the lab works

The screenshots you saw in Part I come from the [Part 3 lab](../03-hands-on/README.md). Here's how it's wired:

<p align="center"><img src="../03-hands-on/diagrams/01-lab.png" width="560" alt="Architecture diagram. A Browser (index.html) talks over the web to a Relay (bridge.py). The relay starts one agent per chat via ACP over a pipe. Four agents are shown: Simulator (agent.py, no account), Claude Code (claude-agent-acp), Codex (codex-acp), and Kiro CLI (kiro-cli acp). All four agents read and write the same Trip folder (lab/trip) containing saved-places.csv and dhaka-plan.docx. Caption: Every chat gets its own agent and session. All of them share the folder."></p>

The browser is the ACP client. It doesn't talk to agents directly — a Python relay (`bridge.py`) sits in between, translating WebSocket messages into the stdio pipe each agent expects. When you pick "Claude Code" from the dropdown, the relay spawns `claude-agent-acp` as a child process, sends `initialize` and `session/new`, and forwards your prompts as `session/prompt`. Every `session/update` from the agent flows back to the browser in real time.

The trip folder (`lab/trip`) is the `cwd` for every session. When Claude Code writes `dhaka-plan.docx`, Codex can read it in the next session. That's the ACP design: the files carry over, the chat doesn't.

## Try it yourself

Pick the path that fits where you are right now.

### Option A: the browser lab (no install)

The [Part 3 lab](../03-hands-on/README.md) runs in your browser with a built-in simulator agent — no AI account, no editor, no install needed. You'll see ACP sessions open, tool calls fire, and permission prompts appear, all from a web page. It even works on a phone.

The lab also supports swapping in real agents (Claude Code, Codex, Kiro CLI) and [continuing the session from your phone](../04-screens/README.md).

### Option B: a 43-line Python client

[`mini_client.py`](mini_client.py) is a minimal ACP client in pure Python — no dependencies beyond the standard library. It launches an agent, negotiates capabilities, opens a session, sends one prompt, auto-approves permissions, and prints every message in both directions.

Try it with the simulator (no AI account needed):

```sh
cd llms/agent-client-protocol/03-hands-on/lab
mkdir -p trip && cp data/saved-places.csv trip/ && cd trip
python3 ../../../acp-explained/mini_client.py "Plan the weekend" -- python3 ../agent.py --ask
```

You'll see the handshake, session setup, tool calls, a permission request, the reply streaming in chunks, and `stop reason: end_turn`.

Swap in a real agent by changing the command after `--`:

```sh
python3 mini_client.py "Describe README.md in one sentence" -- kiro-cli acp
python3 mini_client.py "Describe README.md in one sentence" -- gemini --acp
```

### Option C: set up your editor

If you have [Zed](https://zed.dev/) or a [JetBrains IDE](https://www.jetbrains.com/), you can install agents from the [ACP Registry](https://agentclientprotocol.com/get-started/registry) in a few clicks.

**Zed.** Open the Agent Panel, pick an agent from the registry, start a thread. To add one manually:

```json
{
  "agent_servers": {
    "Kiro CLI": {
      "type": "custom",
      "command": "kiro-cli",
      "args": ["acp"]
    }
  }
}
```

**JetBrains.** Open the AI Chat tool window, expand the mode selector, choose **Install From ACP Registry**. Custom agents go in `~/.jetbrains/acp.json` using the same `agent_servers` shape.

Both configurations boil down to one thing: **the shell command that starts the agent**. Everything after that is ACP.

## Reading the client code

Here's what `mini_client.py` does in 43 lines — essentially the entire protocol:

```python
# 1. Launch the agent as a child process (stdio transport)
agent = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

# 2. Handshake: agree on capabilities
call("initialize", {"protocolVersion": 1, "clientCapabilities": {},
                    "clientInfo": {"name": "mini-client", "version": "0.1"}})

# 3. Open a session in the current folder
session = call("session/new", {"cwd": os.getcwd(), "mcpServers": []})["sessionId"]

# 4. Send one prompt, handle updates and permission requests until the turn ends
result = call("session/prompt", {"sessionId": session,
              "prompt": [{"type": "text", "text": prompt}]})
```

The `call` function sends a request, then loops over the agent's stdout. It prints every line, responds to `session/request_permission` by picking the first option, and returns when it sees the response matching its request `id`. That's the full protocol loop.

## Official SDKs

For anything beyond experimentation, use an SDK — it handles the message loop, reconnection, and type safety:

| Language | Package |
| --- | --- |
| TypeScript | [`@agentclientprotocol/sdk`](https://agentclientprotocol.com/libraries/typescript) |
| Python | [`agent-client-protocol`](https://agentclientprotocol.com/libraries/python) |
| Rust | [`agent-client-protocol`](https://agentclientprotocol.com/libraries/rust) |
| Kotlin / Java | [Kotlin](https://agentclientprotocol.com/libraries/kotlin) and [Java](https://agentclientprotocol.com/libraries/java) libraries |

## Quick reference

| Message | Sent by | Kind | Purpose |
| --- | --- | --- | --- |
| `initialize` | Editor | Request | Agree on version and capabilities |
| `authenticate` | Editor | Request | Sign in (if the agent requires it) |
| `session/new` | Editor | Request | Open a conversation in a project folder |
| `session/load` | Editor | Request | Resume an old conversation (if supported) |
| `session/prompt` | Editor | Request | Send a message, starting a turn |
| `session/cancel` | Editor | Notification | Abort the current turn |
| `session/set_mode` | Editor | Request | Switch the agent's operating mode |
| `session/update` | Agent | Notification | Stream plans, steps, and reply chunks |
| `session/request_permission` | Agent | Request | Ask the user before a risky action |
| `fs/read_text_file`, `fs/write_text_file` | Agent | Request | Read or write through the editor's buffers |
| `terminal/create` and friends | Agent | Request | Run commands in the editor's terminal |

---

## Go further

The [Agent Client Protocol series](../README.md) tells the same story through Maya's weekend trip in Dhaka. Each part goes deeper into one aspect of what you've read here.

| Part | What it covers |
| --- | --- |
| **1. [Switch the agent](../01-bridge/README.md)** | How one app can switch between agents |
| **2. [What happens when you switch](../02-protocol/README.md)** | The messages the app and agent exchange |
| **3. [Lab: one app, three agents](../03-hands-on/README.md)** | A hands-on lab with real and simulated agents |
| **4. [Switch the screen](../04-screens/README.md)** | Start on your laptop, continue from your phone |
| **5. [How it's built](../05-design/README.md)** | The design behind the lab |

---

*Sources: [ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [Protocol overview](https://agentclientprotocol.com/protocol/v1/overview) · [Transports](https://agentclientprotocol.com/protocol/v1/transports) · [Initialization](https://agentclientprotocol.com/protocol/v1/initialization) · [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup) · [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) · [Tool calls](https://agentclientprotocol.com/protocol/v1/tool-calls) · [File system](https://agentclientprotocol.com/protocol/v1/file-system) · [Terminals](https://agentclientprotocol.com/protocol/v1/terminals) · [Session modes](https://agentclientprotocol.com/protocol/v1/session-modes) · [Extensibility](https://agentclientprotocol.com/protocol/v1/extensibility) · [Clients](https://agentclientprotocol.com/get-started/clients) · [Agents](https://agentclientprotocol.com/get-started/agents) · [Zed external agents](https://zed.dev/docs/ai/external-agents) · [JetBrains ACP](https://www.jetbrains.com/help/ai-assistant/acp.html)*
