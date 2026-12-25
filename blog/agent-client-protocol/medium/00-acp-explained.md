# I Built a Chat App That Runs Claude, Codex, and Kiro From a Single Interface. Here's the Protocol That Made It Possible.

**Subtitle:** The Agent Client Protocol is doing for AI agents what LSP did for programming languages — and the whole thing fits in 28 methods.

---

I asked three AI agents the same question. Claude Code used 8 tool calls. Codex used 8. Kiro CLI used 4. Three different strategies, three different results — all running inside the same app, switching between them with a dropdown.

No adapters. No glue code. One protocol.

That protocol is called **ACP** — the Agent Client Protocol. And once I understood how it works, I realized it might be the most important thing happening in the AI tooling space that nobody is talking about.

---

## The integration problem nobody wants to solve

You've probably used an AI coding agent. Maybe Claude Code inside your editor, or Codex in a terminal. These agents do impressive things — they read your files, propose edits, run tests, ask permission before doing anything risky.

But here's what bugged me: every agent needs its own integration with every app. VS Code talks to Claude Code one way. JetBrains talks to it another way. A CLI tool does something else entirely. Multiply that by the number of agents and you get a matrix of custom integrations that grows quadratically.

We solved this exact problem before. For programming languages.

Before the Language Server Protocol, every editor had to build custom support for every language. Ten editors times ten languages meant a hundred half-baked integrations. Then Microsoft introduced LSP: each language ships one server, each editor speaks the protocol once. The N-times-M problem became N-plus-M.

ACP does the same thing for AI agents. Each agent implements the protocol once. Each app implements it once. Any app can run any agent.

## What's actually on the wire

I expected ACP to be complicated. It isn't.

The app launches the agent as a child process. They talk through stdin and stdout — the same pipes that connect any two Unix programs. If you've ever piped `grep` into `sort`, you already understand the transport layer.

Every message is a single line of JSON-RPC 2.0. And there are only two kinds of messages in the entire protocol:

**Requests** have an `id` and expect a response. **Notifications** don't have an `id` and are fire-and-forget. That's it. Twenty-eight methods, all built on this two-message foundation.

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

## Four steps to a conversation

When an app connects to an agent, four things happen:

**Handshake.** The app sends `initialize` with what it offers — file access, terminal, etc. The agent responds with what it can do — load sessions, accept images, list conversations. After this exchange, both sides know exactly what the other supports. Think TCP's three-way handshake, but for AI capabilities.

**Authentication.** Optional. Many local agents skip this entirely. Cloud-hosted agents might need an API key or OAuth token.

**Session.** The app opens a conversation by sending `session/new` with the project directory. The agent returns a session ID — the handle for everything that follows.

**Prompt.** The app sends the user's question. And then things get interesting.

## The heartbeat: what happens during a turn

A "turn" is where ACP earns its keep. The user asks a question, the agent works on it, and eventually the agent finishes. But between the question and the answer, a lot happens.

The agent doesn't just think and respond. It **acts**. It reads files, edits code, runs commands. And it tells you everything it's doing through a stream of notifications:

```json
{
  "sessionUpdate": "tool_call",
  "title": "Reading auth.py",
  "kind": "read",
  "status": "pending"
}
```

That `kind` field — `read`, `edit`, `execute`, `search`, `think` — is what your app uses to pick an icon and decide how to display the action. As the tool runs, status updates flow: `pending` to `in_progress` to `completed` or `failed`.

Before anything risky — writing a file, running a shell command — the agent sends a **permission request**. The app shows "Allow once," "Always allow," or "Reject" to the user. The agent remembers "always" decisions for the rest of the session.

The agent's actual text response streams in as message chunks, word by word. When it's done, it sends back a stop reason: `end_turn`, `cancelled`, `max_tokens`, or `refusal`. The session stays open for the next question.

This is the part that surprised me: every step is inspectable. I could see every JSON-RPC message flowing between my app and the agent. The protocol is completely transparent.

## The moment it clicked

I had all three agents running — Claude Code, Codex, Kiro CLI — each as a separate child process, each with its own ACP session, all pointing at the same project folder.

I asked them all to add a test for a login function. Claude Code read six files before writing anything. Codex jumped straight to the test file. Kiro CLI checked the existing test patterns first, then wrote a focused test with half the tool calls.

Same question. Same project. Same protocol. Completely different approaches.

Then I switched agents mid-project. The new agent couldn't see the old conversation — each session has its own history. But it could read every file the previous agent had written. Because the files are on disk. The protocol just connects the conversation to the filesystem.

That's when ACP clicked for me. It's not about making agents identical. It's about making them **interchangeable**. You pick the one that works for the task at hand.

## Forty-three lines

The protocol is simple enough that a working client fits in 43 lines of Python. Standard library only — no dependencies.

Launch a child process with `subprocess.Popen`. Send `initialize`. Open a session. Send a prompt. Loop through notifications until the response arrives. Handle permission requests by auto-approving. Close the pipe.

Each line maps directly to a protocol step. There's no SDK hiding the complexity because there isn't much complexity to hide.

I turned those 43 lines into the multi-agent chat app I described at the beginning. Add an agent dropdown, give each agent its own process and session, and you have a tool where switching between AI agents is as simple as switching browser tabs.

## What's coming

ACP already works for local agents over stdio. The spec is also defining remote agents — same JSON-RPC messages, but over HTTP or WebSocket instead of pipes. Same protocol, different transport.

The ecosystem is moving fast. The protocol already handles things I haven't covered here — structured forms the agent can present to the user, context compaction when conversations get long, token usage and cost tracking, and extensibility through custom methods that won't collide with the official spec.

ACP is an open protocol, actively developed at [agentclientprotocol.com](https://agentclientprotocol.com).

---

## Try it yourself

I wrote a 12-section guide that walks through every layer of the protocol — from the wire format to a runnable Python client. Diagrams, annotated JSON, and screenshots throughout.

**Full guide:** [The Agent Client Protocol, Explained](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/acp-explained/README.md)

**Hands-on lab:** Build the multi-agent chat app yourself, connect real agents, and inspect every ACP message: [Part 3: Hands-On Lab](https://github.com/codesniffer/tech-talk/tree/main/llms/agent-client-protocol/03-hands-on)

**Official docs:** [agentclientprotocol.com](https://agentclientprotocol.com)
