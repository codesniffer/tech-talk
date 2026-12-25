# I Built a Chat App That Runs Claude, Codex, and Kiro From a Single Interface. Here's the Protocol That Made It Possible.

**Subtitle:** The Agent Client Protocol is doing for AI agents what LSP did for programming languages — and the whole thing fits in 28 methods.

---

I asked three AI agents the same question. Claude Code used 8 tool calls. Codex used 8. Kiro CLI used 4. Three different strategies, three different results — all running inside the same app, switching between them with a dropdown.

No adapters. No glue code. One protocol.

That protocol is called **ACP** — the Agent Client Protocol. And once I understood how it works, I realized it might be the most important thing happening in the AI tooling space that nobody is talking about.

---

## The integration problem nobody wants to solve

You've probably used an AI coding agent — maybe Claude Code, Codex, or GitHub Copilot. These agents do impressive things: they read your files, propose edits, run tests, and ask permission before doing anything risky.

But here's the problem: **every agent needs its own integration with every app.** VS Code talks to Claude Code one way. JetBrains talks to it another way. A CLI tool does something else entirely.

If you have 5 apps and 5 agents, that's **25 custom integrations** — and each one breaks when either side updates. This is called the N×M problem:

![The N×M integration problem — every app needs a custom connector to every agent](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/01-n-by-m.png)

We solved this exact problem before — for programming languages.

Before the **Language Server Protocol (LSP)**, every editor needed custom support for every language. VS Code, Vim, Emacs, JetBrains — each had to build separate integrations for Python, Go, Rust, TypeScript, and so on. Then Microsoft introduced LSP: each language ships one server, each editor speaks the protocol once. The 25-integration problem became a 5+5 problem.

**ACP does the same thing for AI agents.** Each agent implements the protocol once. Each app implements it once. Any app can run any agent.

## What's actually on the wire

I expected ACP to be complicated. It isn't.

Think of it like a phone call. Your app (VS Code, a terminal, your own tool — whatever) starts the agent as a **child process**. They talk through **stdin and stdout** — the same mechanism your operating system uses when you pipe commands together in a terminal. If you've ever run something like `cat file.txt | grep "hello"`, you already understand the transport layer.

Here's the picture:

![How the app and agent communicate through stdin/stdout pipes](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/02-protocol/diagrams/01-pipe.png)

Every message is a single line of **JSON-RPC 2.0** (a lightweight format for sending requests and responses as JSON). There are only two kinds of messages:

- **Requests** have an `id` and expect a response back — like asking a question and waiting for the answer.
- **Notifications** don't have an `id` and are fire-and-forget — like sending a text message you don't need a reply to.

That's the entire foundation. Twenty-eight methods, all built on these two message types.

Here's what a request looks like:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "session/new",
  "params": { "cwd": "/my/project", "mcpServers": [] }
}
```

If you can read JSON, you can read ACP. There's nothing hidden.

---

## Four steps to a conversation

When an app connects to an agent, four things happen in order:

![The four-step lifecycle: initialize, authenticate, session, prompt](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/03-lifecycle.png)

**Step 1 — Handshake.** The app says "here's what I can do" (file access, terminal, browser). The agent replies "here's what I can do" (load old sessions, accept images, etc.). After this exchange, both sides know exactly what the other supports. It's like two people meeting and sharing business cards before getting to work.

**Step 2 — Authentication.** This is optional. Local agents running on your machine usually skip this entirely. Cloud-hosted agents might need an API key or OAuth token.

**Step 3 — Session.** The app opens a conversation by sending `session/new` with the project folder. The agent returns a **session ID** — a unique handle for everything that follows. Think of it like a ticket number for a support conversation.

**Step 4 — Prompt.** The app sends the user's question. And then things get interesting.

---

## The heartbeat: what happens during a turn

A "turn" is where ACP really shines. You ask a question, the agent works on it, and eventually it finishes. But between the question and the answer, **a lot happens** — and ACP makes all of it visible.

The agent doesn't just think and respond. It **acts**. It reads files, edits code, runs commands. And it tells your app everything it's doing through a stream of real-time updates:

![Claude Code mid-turn — thinking, reading files, requesting permission to edit, and streaming its response](https://raw.githubusercontent.com/codesniffer/tech-talk/blog/acp-explained-medium/blog/agent-client-protocol/medium/images/claude-turn.png)

Under the hood, every one of those steps is a JSON-RPC message. When the agent starts reading a file, your app receives a notification like this:

```json
{
  "jsonrpc": "2.0",
  "method": "session/update",
  "params": {
    "kind": "tool_call",
    "title": "Reading auth.py",
    "status": "in_progress"
  }
}
```

That `kind` field — `read`, `edit`, `execute`, `search`, or `think` — tells your app what icon to show. The `status` field updates as the tool runs: `pending` → `in_progress` → `completed` or `failed`.

When the agent wants to do something risky — write a file, run a shell command — it sends a **permission request**:

```json
{
  "jsonrpc": "2.0",
  "id": 5,
  "method": "session/permission",
  "params": {
    "tool": "edit",
    "path": "tests/test_auth.py",
    "description": "Add test_login_success and test_login_invalid_password"
  }
}
```

Your app shows the user three choices: "Allow once," "Always allow," or "Reject." The agent remembers "always" decisions for the rest of the session, so you're not clicking "allow" on every file read.

The agent's actual text response streams in word by word as `agent_message_chunk` notifications. When it's done, it sends a stop reason: `end_turn`, `cancelled`, `max_tokens`, or `refusal`. The session stays open — ready for the next question.

This transparency is what surprised me most. I could see **every** JSON-RPC message flowing between my app and the agent. Nothing is hidden. If something goes wrong, you can see exactly where.

---

## The moment it clicked

I had all three agents running — Claude Code, Codex, Kiro CLI — each as a separate child process, each with its own ACP session, all pointing at the same project folder.

![Switching between agents in the same app — same project, different strategies](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/05-switch.png)

I asked them all to add a test for a login function. Claude Code read six files before writing anything. Codex jumped straight to the test file. Kiro CLI checked the existing test patterns first, then wrote a focused test with half the tool calls.

Same question. Same project. Same protocol. **Completely different approaches.**

Then I switched agents mid-project. The new agent couldn't see the old conversation — each session has its own history. But it could read every file the previous agent had written. Because the files are on disk. The protocol just connects the conversation to the filesystem.

That's when ACP clicked for me. **It's not about making agents identical. It's about making them interchangeable.** You pick the one that works best for the task at hand — just like you'd pick a screwdriver or a wrench from the same toolbox.

---

## Forty-three lines

The protocol is simple enough that a working client fits in **43 lines of Python**. Standard library only — no dependencies, no SDK.

Here's what those lines do:

1. Launch the agent as a child process (`subprocess.Popen`)
2. Send `initialize` — the handshake
3. Open a session with `session/new`
4. Send a prompt — the user's question
5. Loop through notifications until the response arrives
6. Auto-approve permission requests
7. Close the pipe

Each line maps directly to a protocol step. There's no SDK hiding the complexity because there isn't much complexity to hide.

I turned those 43 lines into the multi-agent chat app I described at the beginning. Add an agent dropdown, give each agent its own process and session, and you have a tool where switching between AI agents is as simple as switching browser tabs.

---

## What's coming

ACP already works for local agents over stdio. The spec is also defining **remote agents** — same JSON-RPC messages, but over HTTP or WebSocket instead of pipes. Same protocol, different transport. This means agents could run in the cloud instead of on your machine.

The protocol already handles things I haven't covered here: structured forms the agent can present to the user, context compaction when conversations get long, token usage and cost tracking, and extensibility through custom methods.

ACP is an open protocol, actively developed at [agentclientprotocol.com](https://agentclientprotocol.com).

---

## Try it yourself

I wrote a 12-section guide that walks through every layer of the protocol — from the wire format to a runnable Python client. Diagrams, annotated JSON, and screenshots throughout.

**Full guide:** [The Agent Client Protocol, Explained](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/acp-explained/README.md)

**Hands-on lab:** Build the multi-agent chat app yourself, connect real agents, and inspect every ACP message: [Part 3: Hands-On Lab](https://github.com/codesniffer/tech-talk/tree/main/llms/agent-client-protocol/03-hands-on)

**Official docs:** [agentclientprotocol.com](https://agentclientprotocol.com)
