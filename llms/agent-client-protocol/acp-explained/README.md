# The Agent Client Protocol, Explained

**A complete guide** in the [Agent Client Protocol series](../README.md) · 20 min · 5 figures · A small client you can run

You ask Claude Code to write a test. It reads your file, drafts the code, asks for permission, writes it, and runs the suite — all inside your editor. Then you wonder: what if Gemini CLI would do it differently? You switch agents, ask the same question, and compare. No copy-pasting, no new windows, no lost context.

That seamless switch is possible because both agents speak the same language: the **Agent Client Protocol (ACP)**.

This guide walks through how ACP works, from the idea behind it down to the bytes on the wire. You can read it without writing code. Each section explains the concept first. Optional "Under the hood" boxes show the exact JSON messages.

---

## The problem ACP solves

If you've used a Language Server Protocol (LSP) integration, you've already seen the pattern ACP follows.

Your editor shows code intelligence — completions, error underlines, jump-to-definition. Each language needs its own engine: [Pyright](https://github.com/microsoft/pyright) for Python, [Eclipse JDT LS](https://github.com/eclipse-jdtls/eclipse.jdt.ls) for Java, [clangd](https://clangd.llvm.org/) for C++. Before LSP, every editor had to build a bespoke integration for every language. Ten editors and ten languages meant a hundred integrations, most of them mediocre.

[LSP](https://microsoft.github.io/language-server-protocol/) collapsed that into a single protocol. Each language ships one server. Each editor learns LSP once. Done.

AI agents have the same combinatorial problem today. An agent reads your files, proposes edits, runs commands, and asks for your approval. You want all of that inside your editor — the diffs in your diff view, the terminal output in your terminal, the permission prompts where you expect them. Without a standard, every editor-agent pair needs a custom integration. Three editors and three agents means nine integrations, and the number keeps growing.

ACP is the LSP for agents. Each agent implements the protocol once. Each editor implements it once. Any editor can now run any agent.

<p align="center"><img src="diagrams/01-n-by-m.png" width="560" alt="Two panels. Without ACP: three editors (Zed, JetBrains, Neovim) each connect to three agents (Claude Code, Gemini CLI, Kiro CLI) with crossing lines, nine custom integrations. With ACP: each editor and each agent connects once to a central ACP bar. Caption: the same idea as LSP, which did this for editors and language tools."></p>

| | LSP | ACP |
| --- | --- | --- |
| Connects | Editor ↔ language server | Editor ↔ AI agent |
| Examples | Pyright, JDT LS, clangd | Claude Code, Gemini CLI, Kiro CLI |
| Gives you | Completion, errors, go-to-definition | Plans, edits, commands, answers |
| Runs as | A child process of the editor | A child process of the editor |
| Messages | JSON-RPC | JSON-RPC |

[Zed](https://zed.dev/docs/ai/external-agents) introduced ACP. [JetBrains](https://www.jetbrains.com/help/ai-assistant/acp.html) adopted it. The official registry now lists over 20 editors and more than 50 agents.

---

## Where ACP fits in the stack

Before diving into the protocol, it helps to see the big picture: what talks to what.

<p align="center"><img src="diagrams/02-where-acp-sits.png" width="560" alt="An editor box (chat panel, diff review, terminal, open files, permission prompts) and an agent box (plans the work, calls the model, reads, edits and runs, reports each step, asks before risky steps) joined by a mint ACP box: JSON-RPC 2.0 over stdio, agent is a child process. Below the editor is the project folder, the cwd of each session. Below the agent are its AI model, with its own sign-in, and MCP servers for tools and data. A dashed arrow shows the agent can also open project files itself. Caption: ACP links editor and agent. MCP links the agent to tools."></p>

Three things stand out:

**ACP doesn't carry model traffic.** The agent calls its AI model directly, using its own credentials. Your editor never sees an API key, and the protocol carries no prompts to the LLM — only the structured results the agent produces.

**ACP isn't MCP.** The [Model Context Protocol](https://modelcontextprotocol.io/) connects an agent to external tools and data sources. ACP connects the agent to your editor. They're complementary: your editor can tell the agent which MCP servers to use, and the agent uses MCP to talk to those servers while using ACP to talk back to you.

**The editor owns the screen.** How diffs, plans, and permission prompts look is entirely up to the editor. The agent reports *what happened*; the editor decides *how to show it*.

---

## Try it right now

You don't need to write code to see ACP in action. Both Zed and JetBrains can install agents from the [ACP Registry](https://agentclientprotocol.com/get-started/registry) in a few clicks.

**Zed.** Open the Agent Panel, pick an agent from the registry, and start a thread. To add an agent manually, drop it into `agent_servers` in your settings:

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

**JetBrains IDEs.** Open the AI Chat tool window, expand the mode selector, and choose **Install From ACP Registry**. For custom agents, add them to `~/.jetbrains/acp.json` using the same `agent_servers` shape.

Notice what both configurations boil down to: **the shell command that starts the agent**. Everything after that is ACP.

### The running example

The rest of this guide follows a single request through the protocol. You have the project `~/code/my-app` open in Zed, with Kiro CLI as the agent. You open `src/date.ts` and type:

> Add a test for `parseDate`.

The next three sections trace what happens under the hood: the connection, the session setup, and the turn.

---

## The connection: stdio and JSON-RPC

When you start a thread, Zed launches the agent's command (`kiro-cli acp`) as a child process. From that moment, they communicate through the simplest possible channel: standard I/O.

- Zed writes messages to the agent's **stdin**.
- The agent writes messages to its **stdout**.
- Each message is one line of [JSON-RPC 2.0](https://www.jsonrpc.org/specification).
- The agent uses **stderr** for its own logs, never stdout.

JSON-RPC defines three kinds of message:

| Kind | Has an `id`? | Example |
| --- | --- | --- |
| **Request** | Yes — expects a reply | "Start a session" |
| **Response** | Same `id` as the request | "Here's the session ID" |
| **Notification** | No — fire and forget | "I'm reading `date.ts` now" |

Both sides can send requests. The editor asks the agent to do work. The agent asks the editor for help — to read a file from its buffer, to show a permission prompt, or to run a command in its terminal.

<details>
<summary><strong>Under the hood — a request, a notification, and a response</strong></summary>

```json
→ {"jsonrpc":"2.0","id":3,"method":"session/prompt","params":{"sessionId":"sess_7f3a","prompt":[{"type":"text","text":"Add a test for parseDate"}]}}
← {"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"sess_7f3a","update":{"sessionUpdate":"agent_message_chunk","content":{"type":"text","text":"I'll read "}}}}
← {"jsonrpc":"2.0","id":3,"result":{"stopReason":"end_turn"}}
```

The middle line has no `id`, so it's a notification. The last line carries `id` 3, which answers the request on the first line. The next two sections explain these methods in detail.

</details>

Stdio is the standard transport today. An [HTTP transport](https://agentclientprotocol.com/protocol/v1/transports) for remote agents is in progress.

---

## Session setup: the handshake before any work begins

The agent process is running. Before it can do anything useful, both sides need to agree on what they support. This negotiation happens once per agent, then once per conversation.

<p align="center"><img src="diagrams/03-lifecycle.png" width="560" alt="Five numbered steps. 1 Launch: the editor starts the agent as a child process. 2 initialize: agree on a version, swap capabilities such as fs, terminal, images and loadSession. 3 authenticate: only if the agent lists auth methods. 4 session/new: open a chat in the project folder, with cwd and mcpServers, returning a sessionId. 5 session/prompt: one per message, each one is a turn. Caption: after a turn ends, the session stays open for the next prompt."></p>

### `initialize` — the capability handshake

This is ACP's first exchange. Both sides declare their protocol version and their **capabilities**: what they can do and what they accept.

Zed might say: "I can read and write files for you (`fs`), and I can run commands in my terminal (`terminal`)." The agent might reply: "I accept images in prompts, and I can reload old conversations (`loadSession`)."

Any capability that isn't listed is off the table. This makes the protocol forward-compatible — old editors and old agents simply ignore features they don't know about, and everything keeps working.

### `authenticate` — sign-in (usually skipped)

This step runs only if the agent declares auth methods. Most agents reuse the credentials from their own CLI, so this is typically a no-op.

### `session/new` — opening a conversation

The editor sends two essential pieces of information:

- **`cwd`** — the project folder. In our example, `~/code/my-app`.
- **`mcpServers`** — which MCP tool servers the agent should connect to.

The agent replies with a **`sessionId`**. Every subsequent message for this conversation carries that ID. A single agent process can hold multiple sessions, which is how Zed shows several threads at once without launching extra processes.

<details>
<summary><strong>Under the hood — initialize and session/new</strong></summary>

```json
→ {"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":1,
     "clientCapabilities":{"fs":{"readTextFile":true,"writeTextFile":true},"terminal":true},
     "clientInfo":{"name":"zed","version":"1.0.0"}}}
← {"jsonrpc":"2.0","id":0,"result":{"protocolVersion":1,
     "agentCapabilities":{"loadSession":true,"promptCapabilities":{"image":true,"embeddedContext":true}},
     "agentInfo":{"name":"my-agent","version":"1.0.0"},"authMethods":[]}}
→ {"jsonrpc":"2.0","id":1,"method":"session/new","params":{"cwd":"/home/me/code/my-app","mcpServers":[]}}
← {"jsonrpc":"2.0","id":1,"result":{"sessionId":"sess_7f3a"}}
```

Each message is one line on the wire. They're wrapped here to fit the page.

</details>

---

## A turn: watching the agent work

The session is open. You send your message. What follows is a **turn** — it starts with your prompt and ends when the agent declares it's done.

Here's the full sequence for "Add a test for `parseDate`":

<p align="center"><img src="diagrams/04-turn-in-editor.png" width="560" alt="A sequence between Editor and Agent. The editor sends session/prompt: add a test for parseDate, plus date.ts. The agent sends session/update plan: read, write test, run tests. Then tool_call Read src/date.ts, kind read. Then fs/read_text_file: the editor returns the file, even unsaved edits. Then tool_call Create date.test.ts, kind edit, with a diff. Then session/request_permission: the editor shows Allow or Reject. The editor answers allow_once. The agent sends fs/write_text_file, then terminal/create for npm test in the editor's terminal, then agent_message_chunk: added 3 tests, all pass. Finally the result with stopReason end_turn. Blue arrows: the editor calls the agent. Teal arrows: the agent calls the editor."></p>

Walk through it step by step:

1. **The prompt.** `session/prompt` carries your text. Because `src/date.ts` is open in Zed, the editor attaches it to the message automatically.

2. **The plan.** The agent sends back a checklist of steps. Zed renders it in the sidebar and ticks items off as they complete.

3. **Reading through the editor.** The agent needs the contents of `date.ts`. Because Zed advertised `fs` capabilities, the agent asks *Zed* for the file rather than reading it from disk. This means the agent sees your unsaved edits — the buffer, not the saved version.

4. **A proposed edit.** The agent sends a tool call with kind `edit`, carrying a **diff** that creates `date.test.ts`. Zed renders it in its diff view so you can review before anything is written.

5. **Permission.** Before writing, the agent sends `session/request_permission`. Zed shows "Allow once" and "Reject" in its UI. Your choice goes back to the agent.

6. **Writing and running.** With permission granted, Zed writes the file on the agent's behalf. Then the agent asks Zed to run `npm test` in its terminal — you see the output exactly where you'd expect it.

7. **The streaming reply.** The agent's explanation arrives as small **chunks**, so text appears progressively as it's generated.

8. **The end.** The final response to `session/prompt` carries only a **stop reason** — no content. Everything you saw during the turn came as `session/update` notifications along the way. This is a critical design choice: the editor must collect and display those updates as they arrive, because the final response is intentionally empty.

### What the editor can display

Every progress report is a `session/update` notification. The `sessionUpdate` field tells the editor what kind of update it is:

| `sessionUpdate` | What the editor shows |
| --- | --- |
| `agent_message_chunk` | The agent's reply, streaming in piece by piece |
| `agent_thought_chunk` | The agent's internal reasoning (usually collapsed) |
| `plan` | A checklist of steps with their current status |
| `tool_call` / `tool_call_update` | A step with its status, output, diff, or terminal view |
| `available_commands_update` | Slash commands the agent offers, like `/review` |
| `current_mode_update` | The agent's current mode, like "ask" or "code" |

### How a turn ends

| Stop reason | What happened |
| --- | --- |
| `end_turn` | The agent finished normally |
| `max_tokens` | The model hit its output limit |
| `max_turn_requests` | Too many model calls in a single turn |
| `refusal` | The agent declined to continue |
| `cancelled` | You pressed Stop |

Pressing **Stop** sends a `session/cancel` notification. Zed also answers any pending permission prompt with `cancelled`. The agent wraps up and ends the turn with `cancelled` as the stop reason. Every turn ends cleanly, even interrupted ones.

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

`oldText` is `null` because the file is new. Other permission options include `allow_always` and `reject_always`. All paths in ACP are absolute.

</details>

---

## Who's really in control?

The turn above showed three moments where the editor — not the agent — was in charge:

- **Permissions.** The agent asked; Zed decided how to present the question and relayed your answer.
- **Files.** Because Zed offered `fs`, it mediated every read and write, giving you visibility into everything the agent touches.
- **Terminals.** Because Zed offered `terminal`, `npm test` ran in Zed's terminal where you could watch it in real time.

There's an important caveat, though. The agent runs with your user account. It *can* read files and run commands on its own, bypassing the editor entirely. The protocol makes it *easy* for agents to go through the editor, but it doesn't *enforce* it. Asking first is the agent's choice. So use agents you trust, and keep sensitive files out of folders they work in.

---

## Switching agents mid-project

Here's where ACP pays off. Start a new thread in the same editor window, pick a different agent, and ask a follow-up question. For example:

- **Thread 1:** Claude Code writes the tests.
- **Thread 2:** Gemini CLI reviews them.
- **Thread 3:** Kiro CLI updates the docs.

<p align="center"><img src="diagrams/05-switch.png" width="560" alt="One editor window and one project folder, ~/code/my-app with src/date.ts and src/date.test.ts. Three threads: Thread 1 with Claude Code in session A, Thread 2 with Gemini CLI in session B, Thread 3 with Kiro CLI in session C. Each reads and writes the same project folder. Carries over: the editor and its settings, the files in the project. Starts fresh: the chat history, each agent's own session. Caption: write what the next agent needs into a file, such as PLAN.md."></p>

Each agent is a separate child process with its own `session/new`. Here's what that means in practice:

**What carries over:** The project itself. Every agent works in the same `cwd` and sees the files the previous agent wrote. The test file Claude Code created is immediately visible to Gemini CLI.

**What doesn't carry over:** The conversation history. ACP has no message to hand off a chat transcript between agents. The new agent starts with a blank slate — it knows only the files in the project and whatever you tell it next.

This is why keeping important context in the project matters. Use a `PLAN.md`, a test file, or a code comment. An editor could also inject a summary of the previous chat into the first prompt — that's the editor's prerogative, not part of the protocol.

To resume an earlier conversation with the **same** agent, the editor sends `session/load`. If the agent supports it (declared via the `loadSession` capability), it replays the old conversation as updates, and the editor reconstructs the chat UI.

---

## Modes, commands, and extensions

A few more ACP features show up in everyday use:

**Modes.** Agents can offer operating modes — "ask" for questions, "code" for implementation. The editor shows a selector, and switching sends `session/set_mode`.

**Slash commands.** Agents can register commands like `/review` or `/explain`. The editor auto-completes them as you type.

**Rich content.** Prompts can include text, images, audio, and file attachments. What the agent accepts is declared during `initialize`. Text defaults to Markdown.

**Extensions.** Either side can introduce custom messages. Their method names start with an underscore, and extra fields go under `_meta`. Kiro CLI, for instance, sends 27 proprietary messages like `_kiro/mcp/status`. Editors that don't recognize them simply ignore them — the protocol keeps working.

The [full method list](https://agentclientprotocol.com/protocol/v1/overview) covers more optional features like session listings and session titles. Each one is gated by a capability declaration, so nothing breaks if one side doesn't support it.

---

## Build a client yourself

[`mini_client.py`](mini_client.py) is a 43-line ACP client in pure Python — no dependencies. It does everything described above: launches an agent, negotiates capabilities, opens a session, sends a prompt, auto-approves permissions, and prints every message in both directions.

Start with the lab's simulator agent (no AI account needed). From the repository root:

```sh
cd llms/agent-client-protocol/03-hands-on/lab
mkdir -p trip && cp data/saved-places.csv trip/ && cd trip
python3 ../../../acp-explained/mini_client.py "Plan the weekend" -- python3 ../agent.py --ask
```

You'll see the handshake, the session, two tool calls, a permission request, the reply streaming in chunks, and finally `stop reason: end_turn`. The simulator writes an output file into `trip/` (git-ignored).

Then try a real agent — just swap the command after `--`:

```sh
python3 mini_client.py "Describe README.md in one sentence" -- kiro-cli acp
python3 mini_client.py "Describe README.md in one sentence" -- gemini --acp
```

This minimal client doesn't advertise `fs` or `terminal`, so real agents will read files directly from disk instead of asking the editor. A production editor would advertise both and render the updates accordingly.

For anything beyond experimentation, use an official SDK. It handles the message loop, and you just write handlers:

| Language | Package |
| --- | --- |
| TypeScript | [`@agentclientprotocol/sdk`](https://agentclientprotocol.com/libraries/typescript) |
| Python | [`agent-client-protocol`](https://agentclientprotocol.com/libraries/python) |
| Rust | [`agent-client-protocol`](https://agentclientprotocol.com/libraries/rust) |
| Kotlin / Java | [Kotlin](https://agentclientprotocol.com/libraries/kotlin) and [Java](https://agentclientprotocol.com/libraries/java) libraries |

---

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

## The takeaway

ACP does for AI agents what LSP did for programming languages. By standardizing the conversation between editors and agents, it eliminates the N-times-M integration problem and gives you the freedom to mix and match.

The protocol itself is refreshingly simple: a child process, JSON-RPC over stdio, a capability handshake, sessions, and turns. The editor keeps control of the screen, the files, and the permissions. The agent keeps control of the model and its tools. And you keep the ability to switch between agents — or run several at once — without leaving your editor.

---

## Go further

The [Agent Client Protocol series](../README.md) tells the same story through a narrative: Maya planning a weekend trip in Dhaka. It includes a hands-on lab where you switch between Claude Code, Codex, and Kiro CLI, and even carry the conversation to your phone.

| Part | What it covers |
| --- | --- |
| **1. [Switch the agent](../01-bridge/README.md)** | How one app can switch between agents |
| **2. [What happens when you switch](../02-protocol/README.md)** | The messages the app and agent exchange |
| **3. [Lab: one app, three agents](../03-hands-on/README.md)** | A hands-on lab with real and simulated agents |
| **4. [Switch the screen](../04-screens/README.md)** | Start on your laptop, continue from your phone |
| **5. [How it's built](../05-design/README.md)** | The design behind the lab |

---

*Sources: [ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [Protocol overview](https://agentclientprotocol.com/protocol/v1/overview) · [Transports](https://agentclientprotocol.com/protocol/v1/transports) · [Initialization](https://agentclientprotocol.com/protocol/v1/initialization) · [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup) · [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) · [Tool calls](https://agentclientprotocol.com/protocol/v1/tool-calls) · [File system](https://agentclientprotocol.com/protocol/v1/file-system) · [Terminals](https://agentclientprotocol.com/protocol/v1/terminals) · [Session modes](https://agentclientprotocol.com/protocol/v1/session-modes) · [Extensibility](https://agentclientprotocol.com/protocol/v1/extensibility) · [Clients](https://agentclientprotocol.com/get-started/clients) · [Agents](https://agentclientprotocol.com/get-started/agents) · [Zed external agents](https://zed.dev/docs/ai/external-agents) · [JetBrains ACP](https://www.jetbrains.com/help/ai-assistant/acp.html)*
