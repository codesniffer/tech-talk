# The Agent Client Protocol, Explained

**Subtitle:** How your editor actually talks to Claude Code, Codex, and Kiro CLI — and why ACP is the LSP moment for AI agents

---

*TL;DR: ACP (Agent Client Protocol) is a standard that lets any app talk to any AI coding agent — the same way LSP let any editor talk to any language server. It runs over JSON-RPC on stdin/stdout, uses a capability handshake, and defines sessions, streaming turns, tool calls, and permissions. The entire protocol is 28 methods, and you can build a working client in 43 lines of Python.*

---

## You already use a protocol like this

Every time VS Code completes a function name or underlines a type error, two programs are talking to each other. Your editor sends a message to a **language server** — Pyright for Python, clangd for C++ — and gets an answer back. The protocol between them is LSP, the Language Server Protocol.

Before LSP, ten editors and ten languages meant a hundred integrations, most of them half-baked. LSP fixed this: each language ships one server, each editor speaks the protocol once. Done.

AI coding agents have the same problem right now. Claude Code, Codex, and Kiro CLI all need to read your files, propose edits, run commands, and ask for your permission. Without a standard, every editor builds a custom integration for every agent. Three editors and three agents means nine integrations, and both numbers are growing fast.

**ACP is the LSP for AI agents.** Each agent implements it once. Each app implements it once. Any app can run any agent.

(When I say "app" I mean anything that hosts an agent — a code editor, an IDE, a CLI tool, or a web app. The ACP spec calls this the "client.")

## What's on the wire

ACP messages travel over **stdin/stdout** — the same pipes that connect any two Unix programs. The app launches the agent as a child process and writes JSON to its stdin; the agent writes JSON back to its stdout. No sockets, no ports, no network setup.

Every message is a single line of [JSON-RPC 2.0](https://www.jsonrpc.org/specification). There are exactly two kinds:

- **Requests** have an `id` and expect a response.
- **Notifications** have no `id` and are fire-and-forget.

That's it. The entire ACP protocol — all 28 methods — runs on this two-message foundation.

## The four-step lifecycle

Here's what happens when an app connects to an agent:

**Step 1: Handshake.** The app sends `initialize` with its protocol version and what it offers — file access, terminal, etc. The agent responds with its own capabilities. After this exchange, both sides know exactly what the other supports. This is TCP's three-way handshake, but for AI agents.

**Step 2: Authenticate (optional).** If the agent requires auth, the app sends credentials. Many local agents skip this entirely.

**Step 3: Open a session.** The app sends `session/new` with the project directory and any MCP tool servers. The agent returns a session ID — the handle for the whole conversation.

**Step 4: Prompt.** The app sends `session/prompt` with the user's message, and the fun begins.

## What a turn looks like

A "turn" is the heartbeat of ACP: the user asks something, the agent works on it, and the agent finishes. Here's the interesting part — the response to a prompt doesn't come back immediately. Instead, the agent streams a series of notifications while it works:

```json
{
  "method": "session/update",
  "params": {
    "sessionId": "sess_abc123",
    "update": {
      "sessionUpdate": "tool_call",
      "toolCallId": "call_001",
      "title": "Reading auth.py",
      "kind": "read",
      "status": "pending"
    }
  }
}
```

That's the agent telling your app: "I'm reading auth.py right now." The `kind` field — `read`, `edit`, `execute`, `search`, `think` — tells the app which icon to show. Tool call updates follow with `completed` or `failed` status. Message chunks stream the agent's text response word by word.

Before a risky action like writing a file or running a command, the agent sends a **permission request** with options like "Allow once," "Always allow," or "Reject." The app shows these to the user, who decides. The agent remembers "always" decisions for the rest of the session.

When the agent finishes, it finally responds to the original prompt request with a stop reason: `end_turn`, `cancelled`, `max_tokens`, or `refusal`. The session stays open for the next prompt.

## See it in action

To make this concrete: imagine a chat interface with an agent dropdown. You select Claude Code, Codex, or Kiro CLI, type your question, and the app routes it through ACP to whichever agent you picked.

Each agent runs as its own process with its own ACP session. All sessions point at the same project folder. When you ask the same question, Claude Code might make 8 tool calls while Kiro CLI makes 4 — different strategies, same protocol, same project files.

When you switch agents mid-conversation, the app opens a new session pointed at the same folder. **Files carry over** (they're on disk), but **chat history doesn't** (each agent has its own session). The new agent can read everything the previous one wrote, but starts a fresh conversation.

Every ACP message is inspectable. In the full article, there are screenshots showing the raw JSON-RPC messages flowing between the app and agent — `initialize`, `session/new`, `session/prompt`, and all the streaming updates. The protocol is completely transparent.

## Build your own in 43 lines

The protocol is simple enough that a working client fits in a single Python file — standard library only, no dependencies:

```python
import json, os, subprocess, sys

prompt, cmd = sys.argv[1], sys.argv[sys.argv.index("--") + 1:]
agent = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, text=True, bufsize=1)
next_id = 0

def call(method, params):
    global next_id
    next_id += 1
    msg = {"jsonrpc": "2.0", "id": next_id, "method": method, "params": params}
    agent.stdin.write(json.dumps(msg) + "\n")
    for line in agent.stdout:
        msg = json.loads(line)
        if msg.get("id") == next_id and "method" not in msg:
            return msg.get("result", msg.get("error"))
        if msg.get("method") == "session/request_permission":
            option = msg["params"]["options"][0]["optionId"]
            agent.stdin.write(json.dumps({"jsonrpc": "2.0", "id": msg["id"],
                "result": {"outcome": {"outcome": "selected",
                                       "optionId": option}}}) + "\n")

call("initialize", {"protocolVersion": 1, "clientCapabilities": {},
                    "clientInfo": {"name": "mini-app", "version": "0.1"}})
session = call("session/new", {"cwd": os.getcwd(), "mcpServers": []})["sessionId"]
result = call("session/prompt",
              {"sessionId": session,
               "prompt": [{"type": "text", "text": prompt}]})
print("stop reason:", result.get("stopReason"))
```

Launch the agent, handshake, open a session, send a prompt, handle permission requests, done. Each line maps directly to a protocol step.

## What's next

ACP already works for local agents over stdio. The spec is also defining **remote agents** — same JSON-RPC messages, but over HTTP or WebSocket instead of pipes. Same protocol, different transport. An app that supports both can switch between a local agent and a cloud-hosted one with no changes to its protocol handling.

The ecosystem is growing. Apps like Zed are implementing it. Agents like Claude Code already speak it. ACP is an open protocol, actively developed at [agentclientprotocol.com](https://agentclientprotocol.com).

Beyond the basics, the protocol handles elicitations (structured forms the agent can present), context compaction (summarizing long conversations to free space), usage tracking (tokens consumed, cost per turn), and extensibility through custom methods and capabilities.

---

## Go deeper

- **Full 12-section guide with diagrams and code:** [The Agent Client Protocol, Explained](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/acp-explained/README.md)
- **Hands-on lab** — build a multi-agent chat app, connect real agents, inspect every message: [Part 3: Hands-On Lab](https://github.com/codesniffer/tech-talk/tree/main/llms/agent-client-protocol/03-hands-on)
- **Official ACP documentation:** [agentclientprotocol.com](https://agentclientprotocol.com)
- **Protocol overview** — all 28 methods at a glance: [Protocol v1 Overview](https://agentclientprotocol.com/protocol/v1/overview)
