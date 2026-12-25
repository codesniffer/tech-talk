# I Built a Chat App That Runs Claude, Codex, and Kiro From a Single Interface. Here's the Protocol That Made It Possible.

**Subtitle:** The Agent Client Protocol is doing for AI agents what LSP did for programming languages — and the whole thing fits in 28 methods.

---

I asked three AI agents the same question last week. Claude Code used 8 tool calls. Codex used 8. Kiro CLI used 4. Three different strategies, three different results — all running inside the same app, switching between them with a dropdown.

No adapters. No glue code. One protocol.

That protocol is called **ACP** — the Agent Client Protocol. This is the story of how I went from "what even is this?" to building a working multi-agent app in an afternoon.

---

## It started with a frustration

If you've used an AI coding agent — Claude Code, Codex, GitHub Copilot — you know how powerful they are. They read your files, propose edits, run tests, ask permission before doing anything risky.

But here's what bugged me: **every agent speaks its own language.** VS Code talks to Claude Code one way. JetBrains talks to it another way. A CLI tool does something else entirely. If you have 5 apps and 5 agents, that's 25 custom integrations, and each one breaks when either side updates.

![The N×M integration problem — every app needs a custom connector to every agent](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/01-n-by-m.png)

Sound familiar? It should. We had this exact problem with programming languages. Before Microsoft's **Language Server Protocol (LSP)**, every editor had to build custom support for every language — VS Code for Python, Vim for Go, Emacs for Rust, over and over. LSP fixed it: each language ships one server, each editor speaks the protocol once. The 25-integration problem became 5+5.

ACP is the LSP for AI agents.

## So what does it actually look like?

I'll be honest — I expected something complicated. What I found was almost disappointingly simple.

Your app launches the agent as a child process. They communicate through **stdin and stdout** — the same pipes your operating system uses when you chain commands in a terminal. If you've ever typed `cat file.txt | grep "hello"`, you already understand the transport layer.

![How the app and agent communicate through stdin/stdout pipes](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/02-protocol/diagrams/01-pipe.png)

Every message is a single line of JSON. There are only two kinds: **requests** (which expect a response) and **notifications** (fire-and-forget). That's it. The entire protocol — all 28 methods — is built on this foundation.

## The first conversation

Getting from "app launched agent" to "agent answering questions" takes four steps. I remember drawing this on a whiteboard to convince myself it was really this simple:

![The four-step lifecycle: initialize, authenticate, session, prompt](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/03-lifecycle.png)

First, a **handshake**: the app tells the agent what it can offer (file access, terminal, browser), and the agent replies with its own capabilities. It's like two people exchanging business cards before getting to work.

Then optional **authentication** — local agents skip this, cloud agents might need an API key.

Next, the app opens a **session** by sending the project folder path. The agent returns a session ID — think of it as a ticket number for the conversation.

Finally, the app sends the user's **prompt**. And this is where it got interesting for me.

## Watching the agent think

I expected the agent to disappear into a black box and come back with an answer. Instead, ACP showed me *everything*.

![Claude Code mid-turn — thinking, reading files, requesting permission to edit, and streaming its response](https://raw.githubusercontent.com/codesniffer/tech-talk/blog/acp-explained-medium/blog/agent-client-protocol/medium/images/claude-turn.png)

When I asked Claude Code to "add a test for the login function," I could see it thinking, then reading `auth.py`, then reading `test_auth.py`, then `conftest.py` — each step arriving as a JSON-RPC notification:

```json
{
  "jsonrpc": "2.0",
  "method": "session/update",
  "params": { "kind": "read", "title": "Reading auth.py", "status": "completed" }
}
```

The `kind` field tells your app what's happening — `read`, `edit`, `execute`, `search`, or `think`. The `status` ticks through `pending` → `in_progress` → `completed`. Your app uses these to show icons, progress bars, whatever UI you want.

Then came the part I didn't expect: before editing my test file, the agent **asked permission**. A `session/permission` request arrived, and my app showed three buttons: "Allow once," "Always allow," or "Reject." The agent remembered my "always" choices for the rest of the session.

The response itself streamed in word by word — each chunk a notification. When the agent finished, it sent a stop reason (`end_turn`), and the session sat there waiting for my next question.

I was looking at every message flowing between my app and the agent. Nothing hidden. If something went wrong, I could see exactly where. That transparency changed how I thought about the whole system.

## Putting it together: a mini client

Here's what a full conversation looks like on the wire. Every arrow is a JSON-RPC message over stdin/stdout:

![ACP message sequence — one complete turn showing requests, responses, and notifications with actual JSON-RPC envelopes](https://raw.githubusercontent.com/codesniffer/tech-talk/blog/acp-explained-medium/blog/agent-client-protocol/medium/images/sequence.png)

The yellow arrows are **requests** (they have an `id` and expect a response). The green arrows are **responses** (they match a request's `id`). The purple arrows are **notifications** (no `id`, fire-and-forget). Notice how the orange permission request is the only time the *agent* asks and waits for the *app*.

Now here's the code that handles that entire sequence. This is pseudocode, but every line maps directly to the diagram above:

```python
# 1. Launch the agent and handshake
agent = spawn("claude-code", stdin=PIPE, stdout=PIPE)
send(agent, { method: "initialize", id: 1,
              params: { capabilities: ["files", "terminal"] } })
response = read(agent)                      # agent sends back its capabilities
print("Connected! Agent supports:", response.capabilities)

# 2. Open a session
send(agent, { method: "session/new", id: 2,
              params: { cwd: "/my/project" } })
session = read(agent)
print("Session started:", session.id)       # e.g. "a3f8...c21d"

# 3. Send a prompt and watch the agent work
send(agent, { method: "session/prompt", id: 3,
              params: { sessionId: session.id,
                        message: "Add a test for the login function" } })

# 4. Loop through everything the agent does
while True:
    msg = read(agent)

    if msg.kind == "thinking":
        print(f"[{session.id}] Agent is thinking...")

    elif msg.kind == "tool_call":
        print(f"[{session.id}] Tool: {msg.title} — {msg.status}")
        # e.g. "Tool: Reading auth.py — completed"

    elif msg.kind == "permission":
        print(f"[{session.id}] Agent wants to: {msg.description}")
        send(agent, { id: msg.id, result: "allow" })   # auto-approve

    elif msg.kind == "message_chunk":
        print(msg.text, end="")             # stream the response

    elif msg.kind == "end_turn":
        print(f"\n[{session.id}] Done. Reason: {msg.stop_reason}")
        break
```

That's it. Spawn, handshake, session, prompt, loop. Every `if` branch maps to a different kind of ACP notification. The agent tells you what it's doing, your code decides how to display it.

The real Python client in my guide is 43 lines — not much longer than this pseudocode.

## The moment it clicked

By this point I had all three agents running — Claude Code, Codex, and Kiro CLI — each as its own child process, each with its own ACP session, all pointed at the same project folder.

I gave them all the same task: add a test for a login function. Here's what each conversation looked like:

![Three chat conversations side by side — same user prompt, different agent strategies and responses](https://raw.githubusercontent.com/codesniffer/tech-talk/blog/acp-explained-medium/blog/agent-client-protocol/medium/images/chat-compared.png)

Claude Code read six files before writing anything — **The Researcher**. Codex jumped straight to editing and ran three edit-test-fix cycles — **The Builder**. Kiro CLI searched for existing patterns, read one file, and wrote a focused test in half the calls — **The Surgeon**.

Same question. Same project. Same protocol. Completely different strategies.

Then I switched agents mid-project. The new agent couldn't see the old conversation — sessions are isolated. But it could read every file the previous agent had written, because the files are just on disk. The protocol connects the conversation to the filesystem; it doesn't own the filesystem.

That's when ACP stopped being an abstraction and became a tool I actually wanted. **It's not about making agents identical. It's about making them interchangeable.** You pick the right one for the job, the way you'd pick a screwdriver or a wrench from the same toolbox.

## From 43 lines to a working app

Here's the thing that convinced me ACP was real and not vaporware: a complete, working client fits in **43 lines of Python**. Standard library only. No SDK, no dependencies.

Those 43 lines do exactly what I described above: launch a child process, handshake, open a session, send a prompt, loop through the notifications, auto-approve permissions, done. Each line maps to a protocol step because there just isn't much complexity to hide.

I took those 43 lines and turned them into the multi-agent chat app I started this article with. Add an agent dropdown, give each agent its own process and session, and switching between AI agents becomes as simple as switching browser tabs.

## What's next

ACP already works for local agents over stdio. The spec is defining **remote agents** — same messages, but over HTTP or WebSocket instead of pipes. Same protocol, different transport. Agents in the cloud, not just on your laptop.

There's more I haven't covered: structured forms the agent can present to the user, context compaction for long conversations, token usage tracking, and extensibility through custom methods. The protocol is deeper than it looks.

ACP is open and actively developed at [agentclientprotocol.com](https://agentclientprotocol.com).

---

## Try it yourself

I wrote a 12-section guide that walks through every layer of the protocol — from the wire format to a runnable Python client. Diagrams, annotated JSON, and screenshots throughout.

**Full guide:** [The Agent Client Protocol, Explained](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/acp-explained/README.md)

**Hands-on lab:** Build the multi-agent chat app yourself, connect real agents, and inspect every ACP message: [Part 3: Hands-On Lab](https://github.com/codesniffer/tech-talk/tree/main/llms/agent-client-protocol/03-hands-on)

**Official docs:** [agentclientprotocol.com](https://agentclientprotocol.com)
