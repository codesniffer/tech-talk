# The Agent Client Protocol, Explained

**A complete guide** in the [Agent Client Protocol series](../README.md) · 25 min · 12 sections · Screenshots and diagrams throughout

You know Claude, ChatGPT, and Gemini. The companies behind them build coding agents — Claude Code, Codex, Kiro CLI — that read your files, write code, and run commands inside your app. But how does your app talk to these agents? Through a protocol called **ACP**: the Agent Client Protocol.

This guide explains ACP the way a networking textbook explains TCP/IP — start with the wire format, build up through each layer, then see the whole stack in action. You'll understand every message an app and agent exchange, without running a single line of code.

> **Terminology:** This guide uses **app** for anything that hosts an agent — a code editor like VS Code, an IDE like IntelliJ, a CLI tool, or a web app. The ACP spec calls this the **client**.

---

## 1. The Problem

Your app already speaks a protocol you've probably never thought about: the [Language Server Protocol (LSP)](https://microsoft.github.io/language-server-protocol/).

Every time your app completes a function name or underlines a type error, it's talking to a **language server** — a program that understands one language. [Pyright](https://github.com/microsoft/pyright) understands Python. [clangd](https://clangd.llvm.org/) understands C++. Before LSP, ten apps and ten languages meant a hundred integrations — most of them half-baked. LSP fixed this: each language ships one server, each app learns LSP once. Suddenly every app works well with every language.

AI coding agents have the same problem. Claude Code, Codex, and Kiro CLI all need to read files, propose edits, run commands, and ask for your permission — all inside your app. But without a standard, every app builds a custom integration for every agent. Three apps and three agents = nine integrations, and both numbers are growing.

**ACP is the LSP for AI agents.** Each agent implements it once. Each app implements it once. Any app can run any agent.

<p align="center"><img src="diagrams/01-n-by-m.png" width="560" alt="Two panels. Without ACP: editors and agents connected by crossing lines — many custom integrations. With ACP: each side connects once to a shared protocol bar."></p>

---

## 2. Transport — JSON-RPC over Stdio

Every protocol needs a transport layer. For HTTP it's TCP sockets. For ACP it's **standard I/O** (stdio) — the same stdin/stdout pipes that connect any two Unix programs. A **pipe** is just a one-way data stream between two processes: **stdin** is the input stream a process reads from, and **stdout** is the output stream it writes to.

The app launches the agent as a **child process** and talks to it through its stdin and stdout. No sockets, no ports, no network configuration — just a pipe between two processes on the same machine.

<p align="center"><img src="../02-protocol/diagrams/01-pipe.png" width="560" alt="App and agent connected by stdin/stdout pipes."></p>

Every message on the pipe is a single line of [**JSON-RPC 2.0**](https://www.jsonrpc.org/specification) — a lightweight remote procedure call protocol encoded as JSON. Each message is a JSON object with a `jsonrpc` version field and a `method` name. There are two kinds:

**Requests** carry an `id` and expect a response:

```jsonc
{
  "jsonrpc": "2.0",
  "id": 1,                                    // unique request identifier
  "method": "session/new",                     // the RPC method to call
  "params": { "cwd": "/my/project", "mcpServers": [] }  // method arguments
}
```

**Notifications** have no `id` and expect nothing back:

```jsonc
{
  "jsonrpc": "2.0",
  "method": "session/update",                  // no id — fire-and-forget
  "params": {
    "sessionId": "sess_abc",
    "update": {
      "sessionUpdate": "agent_message_chunk",  // discriminator: what kind of update
      "content": { "type": "text", "text": "Here's the plan..." }
    }
  }
}
```

The rule is simple: if a message has an `id`, the other side must reply. If it doesn't, it's fire-and-forget. The entire ACP protocol — 28 methods — runs on this two-message foundation.

---

## 3. Connect — Handshake and Authentication

Before any work happens, the app and agent agree on what they can do. This is the **initialize** handshake — ACP's equivalent of TCP's three-way handshake. The diagram below shows the full sequence from launch to first prompt:

<p align="center"><img src="diagrams/03-lifecycle.png" width="560" alt="Five steps from launch to first prompt: Launch, initialize, authenticate, session/new, session/prompt."></p>

### The handshake

The app sends `initialize` with its protocol version and the capabilities it offers to the agent — file access, terminal, etc.:

```jsonc
{
  "jsonrpc": "2.0", "id": 0,
  "method": "initialize",
  "params": {
    "protocolVersion": 1,                     // protocol version the app speaks
    "clientCapabilities": {
      "fs": { "readTextFile": true, "writeTextFile": true },  // file access offered
      "terminal": true                        // terminal access offered
    },
    "clientInfo": { "name": "my-app", "version": "1.0" }     // app identity
  }
}
```

The agent responds with its own capabilities — what it can do and what content types it accepts:

```jsonc
{
  "jsonrpc": "2.0", "id": 0,
  "result": {
    "protocolVersion": 1,                     // protocol version the agent speaks
    "agentCapabilities": {
      "loadSession": true,                    // can restore saved sessions
      "promptCapabilities": { "image": true },// accepts images in prompts
      "sessionCapabilities": { "list": true, "resume": true, "close": true }
    },
    "agentInfo": { "name": "claude-code", "version": "1.0" },
    "authMethods": []                         // empty = no auth required
  }
}
```

After this exchange, both sides know exactly what the other supports — which file operations are available, whether the terminal works, and what content types the agent accepts.

### Authentication

If the agent returns `authMethods` in its initialize response, the app must authenticate before continuing. The agent might require an API key, an OAuth token, or a terminal-based login. The app calls `authenticate` with the credentials.

The protocol also supports ongoing auth management:
- **`auth/status`** — check whether the agent is still authenticated
- **`auth/status_update`** — the agent notifies the app when auth state changes (e.g., token expired)
- **`logout`** — end the authenticated session

Authentication is optional — many local agents work without it. But for cloud-hosted or commercial agents, it's how the agent verifies who's calling.

---

## 4. Sessions — Conversations with Context

With the connection established, the app opens a **session** — a conversation tied to a specific project folder. The diagram below shows the three steps every agent follows: initialize once, open a session once, then prompt repeatedly:

<p align="center"><img src="../02-protocol/diagrams/02-setup.png" width="560" alt="Three steps every agent follows: initialize, session/new, session/prompt. Steps 1 and 2 happen once. Step 3 repeats for every question."></p>

### Opening a session

The app sends `session/new` with the project directory and any external tool servers the agent should connect to:

```jsonc
{
  "jsonrpc": "2.0", "id": 1,
  "method": "session/new",
  "params": {
    "cwd": "/home/user/my-project",           // project root directory
    "mcpServers": [                            // external tool servers (MCP)
      {
        "name": "filesystem",                  // server name
        "command": "/usr/bin/mcp-fs",          // how to launch it
        "args": ["--stdio"],
        "env": []
      }
    ]
  }
}
```

The two required fields:
- **`cwd`** — the project's root directory. The agent uses this as its working directory for all file operations and commands.
- **`mcpServers`** — external tool servers the agent should connect to via [MCP (Model Context Protocol)](https://modelcontextprotocol.io). Pass an empty array if none are needed.

The agent responds with a **session ID** — the handle for every subsequent message in this conversation:

```jsonc
{
  "jsonrpc": "2.0", "id": 1,
  "result": { "sessionId": "sess_abc123" }     // use this ID in all future messages
}
```

### Session lifecycle

Sessions aren't just created and abandoned. The protocol defines a full lifecycle:

| Method | What it does |
|---|---|
| `session/new` | Start a fresh conversation (always available) |
| `session/load` | Restore a saved session, replaying its full history as `session/update` notifications |
| `session/resume` | Reconnect to a session without replaying history |
| `session/list` | List all available sessions |
| `session/close` | End a session but keep it restorable |
| `session/delete` | Permanently remove a session |
| `session/set_title` | Give a session a human-readable name |

Here's how sessions move through states:

```
                 session/new
                     │
                     ▼
              ┌─────────────┐
              │    ACTIVE    │◄──── session/load
              │              │◄──── session/resume
              └──────┬───────┘
                     │
              session/close
                     │
                     ▼
              ┌─────────────┐
              │    CLOSED    │
              │ (restorable) │
              └──────┬───────┘
                     │
             session/delete
                     │
                     ▼
              ┌─────────────┐
              │   DELETED    │
              │ (permanent)  │
              └─────────────┘
```

Each method beyond `session/new` requires the agent to advertise the matching capability during initialization. This is the capability negotiation from Section 3 at work — the app only calls what the agent said it supports.

---

## 5. Turns — Prompt, Stream, Respond

A **turn** is one cycle: the user asks a question, the agent works on it, and the agent finishes. This is the heartbeat of ACP. The sequence diagram below shows the full flow — prompt in, streaming updates back, response out:

<p align="center"><img src="../02-protocol/diagrams/03-turn.png" width="560" alt="Sequence diagram of one turn: session/prompt from app to agent, then tool_call, tool_call_update, agent_message_chunk notifications flowing back, ending with the response carrying stopReason: end_turn."></p>

### Sending a prompt

The app sends `session/prompt` with the user's message. This is a request (it has an `id`), so the response won't come until the agent finishes the entire turn — which could take seconds or minutes. Everything in between arrives as notifications:

```jsonc
{
  "jsonrpc": "2.0", "id": 2,
  "method": "session/prompt",
  "params": {
    "sessionId": "sess_abc123",                // which session to prompt
    "prompt": [{ "type": "text", "text": "Add a test for the login function" }]
  }
}
```

### Streaming updates

The agent streams progress as `session/update` notifications. Each carries a `sessionUpdate` discriminator that tells the app what kind of update it is.

**Tool calls** — the agent is doing something:

```jsonc
{
  "jsonrpc": "2.0", "method": "session/update",
  "params": {
    "sessionId": "sess_abc123",
    "update": {
      "sessionUpdate": "tool_call",            // discriminator: this is a tool call
      "toolCallId": "call_001",                // unique ID for this tool call
      "title": "Reading auth.py",              // human-readable description
      "kind": "read",                          // read | edit | execute | search | ...
      "status": "pending"                      // pending → in_progress → completed | failed
    }
  }
}
```

Tool kinds include `read`, `edit`, `delete`, `execute`, `search`, `fetch`, and `think`. The app uses these to pick icons and display treatment.

**Tool call updates** — progress on a running tool. Status flows `pending` → `in_progress` → `completed` (or `failed`):

```jsonc
{
  "sessionUpdate": "tool_call_update",
  "toolCallId": "call_001",                    // matches the tool_call above
  "status": "completed",                       // final status
  "content": [{
    "type": "content",
    "content": { "type": "text", "text": "def login(user, pw): ..." }
  }]
}
```

**Message chunks** — the agent's response, streaming word by word:

```jsonc
{
  "sessionUpdate": "agent_message_chunk",
  "messageId": "msg_001",                      // groups chunks into one message
  "content": { "type": "text", "text": "I'll add a test for the login function..." }
}
```

### Permission requests

Before a risky action — writing a file, running a command — the agent can ask for approval. This is a request (it has an `id`), so the app must respond:

```jsonc
{
  "jsonrpc": "2.0", "id": 5,
  "method": "session/request_permission",
  "params": {
    "sessionId": "sess_abc123",
    "toolCall": { "toolCallId": "call_002" },  // which tool call needs approval
    "options": [
      { "optionId": "allow", "name": "Allow once", "kind": "allow_once" },
      { "optionId": "always", "name": "Always allow", "kind": "allow_always" },
      { "optionId": "reject", "name": "Reject", "kind": "reject_once" }
    ]
  }
}
```

The app shows the options to the user, who decides. The agent remembers "always" decisions for the rest of the session.

### The turn ends

When the agent finishes, it responds to the original `session/prompt` request with a stop reason:

```jsonc
{
  "jsonrpc": "2.0", "id": 2,
  "result": { "stopReason": "end_turn" }       // matches the original request id
}
```

| Stop reason | Meaning |
|---|---|
| `end_turn` | The agent finished normally |
| `cancelled` | The user cancelled the turn |
| `max_tokens` | Hit the context window limit |
| `max_turn_requests` | Too many model calls in one turn |
| `refusal` | The agent declined to continue |

After the response, the session stays open. The app can send another `session/prompt` to continue the conversation.

---

## 6. Capabilities — What Agents Can Do

During a turn, the agent doesn't just think and talk — it **acts**. ACP defines capability layers that let the agent interact with the user's environment, all mediated by the app. The diagram below shows where ACP sits in the architecture:

<p align="center"><img src="diagrams/02-where-acp-sits.png" width="560" alt="Architecture diagram: App on the left, connected via ACP to the Agent in the middle, which connects to the LLM and MCP tool servers on the right."></p>

### Filesystem

The agent reads and writes files **through the app**, not directly. This lets the app show diffs, track changes, and enforce policies:

```jsonc
{
  "method": "fs/read_text_file",
  "params": {
    "sessionId": "sess_abc",                   // which session
    "path": "/home/user/project/auth.py"       // absolute file path
  }
}
```

The app returns the file contents. For writes, the agent sends the new text and the app can show a diff before applying it. Both methods require the app to have advertised the matching capability (`fs.readTextFile`, `fs.writeTextFile`) during initialization.

### Terminals

The agent runs commands through the app's terminal system:

```jsonc
{
  "method": "terminal/create",
  "params": {
    "sessionId": "sess_abc",
    "command": "npm",                          // command to run
    "args": ["test"],                          // command arguments
    "cwd": "/home/user/project"                // working directory
  }
}
```

The app starts the command and returns a `terminalId`. The agent can then:
- **`terminal/output`** — read the output so far
- **`terminal/wait_for_exit`** — block until the command finishes
- **`terminal/kill`** — terminate the command
- **`terminal/release`** — free the terminal's resources

The app runs the command itself and applies its own security policies — the agent's permission request does not bypass them.

### MCP — External tools

[MCP (Model Context Protocol)](https://modelcontextprotocol.io) connects agents to external data sources and tools — databases, APIs, documentation servers. The app passes MCP server configurations when creating a session (`mcpServers` in `session/new`), and the agent connects to them.

ACP handles the **app ↔ agent** channel. MCP handles the **agent ↔ tools** channel. Together they give the agent access to both your local environment and external services.

### Plans and modes

Agents can share their **execution plan** before acting. The plan arrives as a `session/update` notification with structured entries:

```jsonc
{
  "sessionUpdate": "plan",
  "entries": [
    { "content": "Read the existing test file", "priority": "high", "status": "pending" },
    { "content": "Write new test cases", "priority": "high", "status": "pending" },
    { "content": "Run the test suite", "priority": "medium", "status": "pending" }
  ]
}
```

The app shows this plan to the user. As the agent works, it sends `plan_update` notifications to mark entries as in-progress or completed.

Sessions can also switch **modes** via `session/set_mode` — for example, between a planning mode (think but don't act) and an auto-approve mode (act without asking). The available modes and their effects are agent-specific.

---

## 7. Remote Agents

Everything so far assumes the agent runs as a local child process over stdio. But ACP is designed for **remote agents** too.

A remote agent runs in the cloud or on separate infrastructure. Instead of stdin/stdout, it communicates over **HTTP** or **WebSocket** — the same JSON-RPC messages, different transport.

| | Local agent | Remote agent |
|---|---|---|
| **Transport** | stdin/stdout | HTTP or WebSocket |
| **Process** | App's child process | Separate server |
| **Latency** | Microseconds | Network-dependent |
| **Protocol messages** | Identical | Identical |
| **Capability negotiation** | Same | Same |

The protocol layer is identical — `initialize`, `session/new`, `session/prompt`, `session/update` — only the bytes travel differently. An app that supports both transports can switch between a local agent and a cloud-hosted agent with no changes to its protocol handling.

Remote transport is still being finalized in the ACP specification. The local stdio transport is fully specified and widely implemented today. As remote support matures, the same protocol you've learned in this guide will work across the network.

---

## 8. See It in Action — A Multi-Agent Chat App

You now know the full protocol stack — transport, handshake, sessions, turns, capabilities, and remote transport. Let's see what it enables: a **chat application** where you pick which agent answers your question and switch between them freely.

### One app, three agents

Imagine a chat interface with an agent dropdown. You select Claude Code, Codex, or Kiro CLI, type your question, and the app routes it through ACP to the selected agent.

<p align="center"><img src="../01-bridge/diagrams/03-trip-planner.png" width="560" alt="A trip planner chat app with an agent dropdown showing Claude Code, Codex, and Kiro CLI."></p>

Each agent runs as a separate process. Each gets its own ACP session. All sessions point to the same project folder. The app is just a client that speaks the protocol you've been reading about.

### Same question, different agents

Here's what happens when three agents answer the same question. Each reads the project files, makes a plan, and responds — but they use different tools and strategies.

**Claude Code** — 8 tool calls:

<p align="center"><img src="../03-hands-on/images/claude.png" width="560" alt="Claude Code responding to a prompt, showing 8 tool calls including file reads and writes."></p>

**Codex** — 8 tool calls:

<p align="center"><img src="../03-hands-on/images/codex.png" width="560" alt="Codex responding to the same prompt with 8 tool calls."></p>

**Kiro CLI** — 4 tool calls:

<p align="center"><img src="../03-hands-on/images/kiro.png" width="560" alt="Kiro CLI responding with a more concise 4 tool calls."></p>

Same protocol, same project folder, different results. That's the power of ACP — agents are interchangeable. You pick the one that works best for the task.

### Switching agents

When you switch agents, the app starts a new ACP session pointing to the same project folder. **Files carry over** (they're on disk), but **chat history doesn't** (each agent has its own session). The new agent can read the files the previous one wrote, but it starts a fresh conversation.

<p align="center"><img src="diagrams/05-switch.png" width="560" alt="Switching agents: a shared project folder in the middle, with separate ACP sessions on each side."></p>

### Under the hood — the message log

Every ACP message is inspectable. The screenshot below shows the raw protocol exchange — `initialize`, `session/new`, `session/prompt`, and all the `session/update` notifications streaming back:

<p align="center"><img src="../03-hands-on/images/sim-acp.png" width="560" alt="ACP message inspector showing the raw JSON-RPC messages between app and agent."></p>

Each line is one of the JSON-RPC messages from Sections 2–5. The protocol is transparent — there's nothing hidden between the app and the agent.

---

## 9. From Protocol to Code — Pseudo-Code

You've seen the protocol layers (Sections 2–6) and a working app (Section 8). Now let's translate the protocol into code — first as pseudo-code, then as real Python in the next section. The diagram below shows a complete turn from the app's perspective:

<p align="center"><img src="diagrams/04-turn-in-editor.png" width="560" alt="A complete turn in an app: the prompt goes in, tool calls and message chunks stream back, the response closes the turn."></p>

### Launch and initialize

```
agent = start_child_process("claude-code", "--stdio")

send(agent, {
  id: 0, method: "initialize",
  params: {
    protocolVersion: 1,
    clientCapabilities: { fs: { readTextFile: true }, terminal: true },
    clientInfo: { name: "my-app", version: "0.1" }
  }
})

response = receive(agent)
// response.result.agentCapabilities — what the agent supports
// response.result.authMethods — empty means no auth needed
```

### Authenticate (if required)

```
if response.result.authMethods is not empty:
    send(agent, { id: 1, method: "authenticate", params: { ... } })
    auth_result = receive(agent)
```

### Open a session

```
send(agent, {
  id: 2, method: "session/new",
  params: { cwd: "/home/user/project", mcpServers: [] }
})

sessionId = receive(agent).result.sessionId
```

### Send a prompt and handle updates

```
send(agent, {
  id: 3, method: "session/prompt",
  params: {
    sessionId: sessionId,
    prompt: [{ type: "text", text: "Add a test for the login function" }]
  }
})

loop:
    message = receive(agent)

    if message has no id:                              // notification
        update = message.params.update
        switch update.sessionUpdate:
            "agent_message_chunk" → print(update.content.text)
            "tool_call"          → print("🔧", update.title, update.kind)
            "tool_call_update"   → print("  ", update.status)

    if message.method == "session/request_permission": // agent asks permission
        show options to user, get their choice
        send(agent, {
          id: message.id,
          result: { outcome: { outcome: "selected", optionId: chosen } }
        })

    if message.id == 3 and message has no method:      // the response
        print("Done:", message.result.stopReason)
        break
```

### Switch agents

```
agent2 = start_child_process("codex", "--stdio")
send(agent2, { id: 0, method: "initialize", ... })
receive(agent2)
send(agent2, { id: 1, method: "session/new", params: { cwd: "/home/user/project", ... } })
session2 = receive(agent2).result.sessionId
// Same project folder, different agent — files are shared, history is not
```

---

## 10. From Pseudo-Code to Python — `mini_client.py`

Here's the pseudo-code from Section 9 as a **runnable 43-line Python script**. Standard library only — no dependencies. The screenshot below shows the chat app this client powers:

<p align="center"><img src="../03-hands-on/images/sim-swap.png" width="560" alt="A chat application running with an agent, showing a conversation with tool calls and responses."></p>

```python
"""A tiny ACP client: start an agent, open a session, send one prompt.

Usage:  python3 mini_client.py "your prompt" -- <agent command>
e.g.    python3 mini_client.py "Summarise README.md" -- kiro-cli acp
"""
import json, os, subprocess, sys

prompt, cmd = sys.argv[1], sys.argv[sys.argv.index("--") + 1:]
agent = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, text=True, bufsize=1)
next_id = 0


def send(msg):
    print("→", json.dumps(msg)[:160])
    agent.stdin.write(json.dumps(msg) + "\n")


def call(method, params):
    """Send a request and handle everything until the agent replies."""
    global next_id
    next_id += 1
    send({"jsonrpc": "2.0", "id": next_id, "method": method, "params": params})
    for line in agent.stdout:
        msg = json.loads(line)
        print("←", line.strip()[:160])
        if msg.get("id") == next_id and "method" not in msg:
            return msg.get("result", msg.get("error"))
        if msg.get("method") == "session/request_permission":
            option = msg["params"]["options"][0]["optionId"]
            send({"jsonrpc": "2.0", "id": msg["id"],
                  "result": {"outcome": {"outcome": "selected",
                                         "optionId": option}}})
        elif "id" in msg and "method" in msg:
            send({"jsonrpc": "2.0", "id": msg["id"],
                  "error": {"code": -32601, "message": "Method not found"}})


call("initialize", {"protocolVersion": 1, "clientCapabilities": {},
                    "clientInfo": {"name": "mini-app", "version": "0.1"}})
session = call("session/new",
               {"cwd": os.getcwd(), "mcpServers": []})["sessionId"]
result  = call("session/prompt",
               {"sessionId": session,
                "prompt": [{"type": "text", "text": prompt}]})
print("stop reason:", result.get("stopReason"))
agent.stdin.close()
agent.wait(timeout=5)
```

### How it maps to the protocol

| Line | Protocol step | Section |
|---|---|---|
| `subprocess.Popen(cmd, stdin=PIPE, stdout=PIPE)` | Transport — launch agent over stdio | §2 |
| `call("initialize", ...)` | Handshake — swap capabilities | §3 |
| `call("session/new", ...)` | Session — open a conversation | §4 |
| `call("session/prompt", ...)` | Turn — send prompt, stream updates | §5 |
| `session/request_permission` handling | Permission — approve risky actions | §5 |
| `agent.stdin.close()` | Disconnect — close the pipe | §2 |

The `call` function is the protocol loop from Section 9: send a request, process every notification and permission request that arrives, and return when the matching response comes back. In 43 lines, you have a working ACP client.

---

## 11. The Full Picture

You now understand the core protocol — transport, handshake, sessions, turns, and capabilities. Real-world agents use several additional features that build on these same layers. The screenshot below shows the same ACP-powered app running on a phone — same protocol, different screen:

<p align="center"><img src="../04-screens/images/phone-swap.png" width="300" alt="The chat app running on a phone, showing the same ACP-powered conversation on a mobile screen."></p>

### Elicitations (extends §5 — Turns)

Permission requests are yes/no. **Elicitations** let the agent ask structured questions — forms with text fields, dropdowns, or URLs. The agent sends `elicitation/create`; the app renders the form; the user fills it in; the app sends `elicitation/complete`. This is how an agent might ask *"Which database should I connect to?"* or *"What branch should I deploy?"*

### Context compaction (extends §4 — Sessions)

Long conversations fill up the context window. When this happens, the agent can **compact** the conversation — summarize older messages to free space. It sends `compaction_update` with status `in_progress`, streams the summary via `compaction_summary_chunk`, and finishes with status `completed`. The session continues seamlessly with the compacted context.

### Usage and cost (extends §5 — Turns)

After processing, the agent can report token usage and cost via a `session/update` notification:

```jsonc
{
  "sessionUpdate": "usage_update",
  "used": 4200,                                // tokens consumed this turn
  "size": 128000,                              // total context window size
  "cost": { "amount": 0.003, "currency": "USD" }  // cost of this turn
}
```

Apps use `used` and `size` to show a context-window progress bar, and `cost` to display a running total.

### Extensibility

ACP is designed to grow without breaking existing implementations:

- **`_meta` fields** — any object in the protocol can carry a `_meta` field for custom data
- **Custom methods** — use an underscore prefix (e.g., `_myTool/analyze`) so they never collide with official methods
- **Custom capabilities** — advertised during initialization, so both sides know what's available
- **Conventions** — object keys use `camelCase`, discriminator values use `snake_case`, file paths must be absolute, line numbers are 1-based

These rules keep the protocol predictable as it evolves. An app that ignores fields it doesn't understand will keep working as agents add new features.

---

## 12. Go Further

ACP is an open protocol, actively developed at [agentclientprotocol.com](https://agentclientprotocol.com). Apps like Zed are implementing it. Agents like Claude Code already speak it. The ecosystem is growing.

### Try it yourself

Build a multi-agent chat app that connects to real agents, inspect every ACP message, and switch between agents in real time:

- [Part 3: Hands-On Lab](../03-hands-on/README.md) — run the simulator, connect agents, inspect the protocol
- [Part 4: Every Screen](../04-screens/README.md) — run the lab from your phone

### Read the full series

- [The Agent Client Protocol](../README.md) — all five parts, from concept to system design

### Official documentation

- [Introduction](https://agentclientprotocol.com/get-started/introduction) — what ACP is and why it exists
- [Protocol Overview](https://agentclientprotocol.com/protocol/v1/overview) — all 28 methods at a glance
- [Initialization](https://agentclientprotocol.com/protocol/v1/initialization) — capability negotiation in detail
- [Session Setup](https://agentclientprotocol.com/protocol/v1/session-setup) — sessions, MCP servers, and lifecycle
- [Prompt Turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) — the full turn flow with all update types
