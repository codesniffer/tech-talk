# What Happens When You Switch Agents? The Messages Behind ACP

*Part 2 of 5 in the Agent Client Protocol series. The full series, diagrams and runnable lab are [on GitHub](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md).*

*In [Part 1](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/01-bridge/README.md), Maya switched from Claude Code to Codex in one app without retyping anything. This part follows the actual messages the app and the agents send each other, and shows why Codex starts with no memory of the chat but can still pick up the plan.*

Each section starts with what Maya sees and then explains what the programs said to each other. The **Under the hood** boxes show the exact messages, and you can skip every one of them and still follow the story. All the messages from this article are also in one file, the [23-line trace](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/trace.jsonl).

## The app starts the agent

When Maya picks **Claude Code** from the dropdown, the trip planner starts Claude Code as a separate program on her computer. The two programs then talk through a **pipe**: the app writes messages into the agent's input, and reads the agent's replies from its output. Nothing goes over the network between them.

![On Maya's computer, the trip planner starts Claude Code as a program. Messages such as session/prompt go into the agent, and messages such as session/update come out of it, one JSON message per line.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/02-protocol/diagrams/01-pipe.png)

Every message is one line of text in a format called **JSON**, and each line carries a label that says what it is, such as `session/prompt` or `session/update`. This setup is the standard way ACP connects an app and an agent ([Transports](https://agentclientprotocol.com/protocol/v1/transports)).

Kiro CLI speaks ACP itself, so the app starts it with `kiro-cli acp`. Codex and Claude Code join through the small translators mentioned in Part 1, [codex-acp](https://github.com/zed-industries/codex-acp) and [claude-agent-acp](https://github.com/zed-industries/claude-agent-acp). The app starts the translator, the translator talks to the agent in the agent's own way, and the app sees the same kind of messages either way.

### Under the hood: three kinds of message

ACP messages follow [JSON-RPC 2.0](https://www.jsonrpc.org/specification). There are three kinds, and you can tell them apart by two fields.

- **Request**: Has a `method`? yes; Has an `id`? yes; Needs a reply? yes, with the same `id`
- **Response**: Has a `method`? no; Has an `id`? yes; Needs a reply? no
- **Notification**: Has a `method`? yes; Has an `id`? no; Needs a reply? no

The pipe has three rules worth knowing. Each message is one line, so a message can't contain a raw line break. The agent may write log text to a separate error output, but never to its normal output. Either side may send a message at any time, so the app has to keep reading the pipe even while it waits for a particular reply.

## Three steps before any work

Before Claude Code reads a single file, the app and the agent go through three steps. The first two happen once per agent, and the third repeats for every question Maya asks.

![Three steps. initialize: the app says hello and the agent answers with its protocol version and features. session/new: the app names the folder C:\Trips\Dhaka and the agent answers with a session ID. session/prompt: the app sends the question and the agent answers with updates, then done.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/02-protocol/diagrams/02-setup.png)

1. **Hello.** The app sends `initialize`, which says which version of ACP it speaks. The agent answers with the version it will use and a list of features it supports, such as "I can reload an old conversation" or "you may send me images".
2. **Open a conversation.** The app sends `session/new` with the folder to work in, `C:\Trips\Dhaka`. The agent answers with a **session ID**, a long code that names this conversation from now on.
3. **Ask.** The app sends `session/prompt` with Maya's words and the session ID. This starts a **turn**: everything the agent does until it says it's finished.

### Under the hood: hello and a new session

The hello, and Claude Code's real answer, trimmed:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":1,"clientCapabilities":{},"clientInfo":{"name":"trip-planner","version":"0.1"}}}
{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":1,"agentCapabilities":{"loadSession":true,"promptCapabilities":{"image":true,"embeddedContext":true}},"agentInfo":{"name":"@agentclientprotocol/claude-agent-acp","title":"Claude Agent","version":"0.118.0"},"authMethods":[]}}
```

`loadSession: true` means the agent can reload an old conversation. `image` and `embeddedContext` mean the app may put pictures and file contents into a question. The empty `clientCapabilities` says the app offers no extra services, and anything left out counts as "not supported" ([Initialization](https://agentclientprotocol.com/protocol/v1/initialization)).

Opening the conversation:

```json
{"jsonrpc":"2.0","id":2,"method":"session/new","params":{"cwd":"C:\\Trips\\Dhaka","mcpServers":[]}}
{"jsonrpc":"2.0","id":2,"result":{"sessionId":"70d3b0a7-60e3-4919-b479-3494f3255195"}}
```

`cwd` must be a full path, and JSON writes each backslash twice. The empty `mcpServers` list is where an app could hand the agent extra tools through the [Model Context Protocol](https://modelcontextprotocol.io/), such as a service that checks opening hours ([Session setup](https://agentclientprotocol.com/protocol/v1/session-setup)).

## One question, one turn

Maya types "Plan my weekend." While Claude Code works, her screen fills in: a row that says "Read saved-places.txt" with a spinner, a check mark when the read is done, a second row for writing `dhaka-plan.docx`, and then the plan itself, appearing a few words at a time.

Every one of those changes on her screen comes from a separate message.

![A sequence. The app sends session/prompt. The agent sends tool_call and tool_call_update for reading saved-places.txt, then for writing dhaka-plan.docx, then two agent_message_chunk pieces of the plan. Last, it answers request 3 with stopReason end_turn.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/02-protocol/diagrams/03-turn.png)

- **`tool_call`** says the agent is starting an action, such as reading a file. The app draws a new row with a spinner.
- **`tool_call_update`** changes that same row, for example from "pending" to "completed". Each action has its own ID, so the app knows which row to update.
- **`agent_message_chunk`** carries the next piece of the answer. The app adds each piece to the end of the text, which is why the plan appears word by word.
- **The response** to the original question comes last. It holds a single field, `stopReason`, which is `end_turn` when the agent finished normally.

The plan isn't inside that last message. It arrived earlier, in the chunks, and the final response only says the turn is over. An app that saved only the final response would know the work finished and have no copy of the work.

### Under the hood: the messages of one turn

The question:

```json
{"jsonrpc":"2.0","id":3,"method":"session/prompt","params":{"sessionId":"70d3b0a7-…","prompt":[{"type":"text","text":"Plan a weekend in Dhaka from my saved places. Save it as dhaka-plan.docx."}]}}
```

A few of the updates. They are notifications, so they have no `id`:

```json
{"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"70d3b0a7-…","update":{"sessionUpdate":"tool_call","toolCallId":"read-1","title":"Read saved-places.txt","kind":"read","status":"pending"}}}
{"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"70d3b0a7-…","update":{"sessionUpdate":"tool_call_update","toolCallId":"read-1","status":"completed"}}}
{"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"70d3b0a7-…","update":{"sessionUpdate":"agent_message_chunk","content":{"type":"text","text":"Day 1: Lalbagh Fort, "}}}}
```

The end of the turn, with the same `id` as the question:

```json
{"jsonrpc":"2.0","id":3,"result":{"stopReason":"end_turn"}}
```

Other values of `stopReason` are `max_tokens` (the answer hit its length limit), `max_turn_requests` (the agent hit its limit of steps), `refusal` (the agent declined) and `cancelled` (Maya pressed Stop). The full list of update types also includes `agent_thought_chunk` for the agent's reasoning and `plan` for a to-do list of steps ([Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn), [Tool calls](https://agentclientprotocol.com/protocol/v1/tool-calls)).

## Same question, three agents

To see how much the agents really have in common, we gave Claude Code, Codex and Kiro CLI the same folder and the same question: "Read saved-places.txt. How many places does it list?" The file had five lines, and we recorded every message each agent sent back.

![Real runs. Claude Code ran ls, read the file, replied in one piece and ended. Codex thought, wrote a short note in four pieces, read the file, thought again, replied in four pieces and ended. Kiro CLI ran one command, replied in two pieces and ended, and also sent 27 Kiro-only messages.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/02-protocol/diagrams/04-three-agents.png)

All three answered "5 places" and ended with `end_turn`, but each one took different steps:

- **Claude Code** first listed the folder's contents, then read the file and replied in one piece.
- **Codex** sent its reasoning as `agent_thought_chunk` updates, said what it was about to do, read the file, and sent its reply in four small pieces.
- **Kiro CLI** ran one command and replied in two pieces. It also sent 27 extra messages whose names start with `_kiro/`, such as `_kiro/mcp/status`.

The trip planner didn't need special code for any of them. Every step arrived as one of the same few message types, so the app drew each agent's work the same way. The `_kiro/` messages are **extensions**: ACP reserves names that start with an underscore for an agent's own extras. These ones were notifications, and an app should ignore notifications it doesn't recognise ([Extensibility](https://agentclientprotocol.com/protocol/v1/extensibility)).

### Under the hood: what each agent said at hello

These are the real `initialize` answers from our test runs, cut down to the fields that matter here.

- **`protocolVersion`**: Claude Code: 1; Codex: 1; Kiro CLI: 1
- **`loadSession`**: Claude Code: true; Codex: true; Kiro CLI: true
- **Images in questions**: Claude Code: yes; Codex: yes; Kiro CLI: yes
- **Sign-in methods offered**: Claude Code: none; Codex: API key, ChatGPT; Kiro CLI: none
- **Session ID looks like**: Claude Code: `70d3b0a7-60e3-…`; Codex: `01a298b1-c824-…`; Kiro CLI: `sess_d9197145-…`

Codex lists two ways to sign in, which an app can show as a sign-in screen. On our test machine, the other two were already signed in and listed none. The session IDs have different shapes because each agent makes its own, and the app should treat them as opaque text.

## What happens when Maya switches

Claude Code wrote the plan, but it has too much walking. Maya switches the dropdown to **Codex** and types: "Read dhaka-plan.docx and cut the walking."

Behind the dropdown, the app repeats the three steps with Codex: it starts the Codex program, says hello, opens a new session in the same folder, `C:\Trips\Dhaka`, and sends Maya's question. Codex answers with its own session ID, `01a298b1-…`. The app keeps the Claude Code session too, so Maya could switch back later.

![The trip planner connects to Claude Code, session 70d3b0a7, which remembers Plan my weekend, and to Codex, session 01a298b1, which remembers Cut the walking. There is no link between the two chats. Both read and write the same C:\Trips\Dhaka folder.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/02-protocol/diagrams/05-switch.png)

Codex doesn't remember anything Maya told Claude Code, for three reasons:

- **The chat lives inside the agent.** Each agent keeps the history of its own sessions. The app only holds the session ID, which is a name, not the conversation.
- **ACP has no "copy this chat" message.** Reloading a conversation with `session/load` works only with the agent that created it. Codex can't load a Claude Code session.
- **The agents may not even share a model.** Claude Code and Codex run on AI models from different companies, so there is no shared memory to draw on.

What Codex does have is the folder. Its first message in the trace is a `tool_call` that reads `dhaka-plan.docx`, which is how it learns what Claude Code planned. If the important facts live in files, the next agent can always read them.

An app can also help directly. It can put a short recap, or the full text of a file, into the first question it sends the new agent. The `embeddedContext` feature that all three agents reported at hello allows exactly that.

### Under the hood: switching, and handing over a file

The Codex connection starts from the beginning, with its own numbering. Request `1` is its `initialize`, and request `3` is Maya's question:

```json
{"jsonrpc":"2.0","id":2,"method":"session/new","params":{"cwd":"C:\\Trips\\Dhaka","mcpServers":[]}}
{"jsonrpc":"2.0","id":2,"result":{"sessionId":"01a298b1-c824-7252-9adf-e2c8e6af8021"}}
{"jsonrpc":"2.0","id":3,"method":"session/prompt","params":{"sessionId":"01a298b1-…","prompt":[{"type":"text","text":"Read dhaka-plan.docx and cut the walking."}]}}
```

Each connection keeps its own request numbers, so an app talking to two agents can see `id: 3` from both. It has to track requests per connection.

To hand the new agent a file directly, the app can add a `resource` block to the question. The agent then gets the file's text without having to read it:

```json
{"type":"resource","resource":{"uri":"file:///C:/Trips/Dhaka/notes.txt","mimeType":"text/plain","text":"Too much walking on day 1."}}
```

See [Content](https://agentclientprotocol.com/protocol/v1/content) and [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup).

## Stopping and coming back

Two other moments matter when you switch agents often.

- **Maya presses Stop** because the plan is going the wrong way. The app sends `session/cancel` with the session ID. The agent stops its work and answers the open question with `stopReason: "cancelled"`. Stopping doesn't undo work that already finished, so a file the agent saved before the Stop is still in the folder.
- **Maya closes the app and opens it tomorrow.** The app starts Claude Code again and sends `session/load` with yesterday's session ID. Because Claude Code said `loadSession: true` at hello, it replays the old conversation as updates, and the app rebuilds the chat on screen. A replayed "saved the file" is a record of what happened, not a request to save it again.

### Under the hood: cancel and load

```json
{"jsonrpc":"2.0","method":"session/cancel","params":{"sessionId":"70d3b0a7-…"}}
{"jsonrpc":"2.0","id":3,"result":{"stopReason":"cancelled"}}
{"jsonrpc":"2.0","id":4,"method":"session/load","params":{"sessionId":"70d3b0a7-…","cwd":"C:\\Trips\\Dhaka","mcpServers":[]}}
```

`session/cancel` is a notification, so it gets no reply of its own. The agent answers the original `session/prompt` instead. For `session/load`, the agent sends the whole history as `session/update` messages and answers request 4 only when the replay is finished. An app must call `session/load` only if the agent reported `loadSession: true` ([Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn), [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup)).

## Try it with the trace

Open the [trace](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/trace.jsonl). Lines 1–12 are the Claude Code connection and lines 13–23 are the Codex connection.

1. Find the two `session/new` lines. Both use the same `cwd`, and each gets a different `sessionId`.
2. Cover the last line of the Claude Code part. You can still read the plan, but you can't prove the turn finished.
3. Now uncover it and cover the `agent_message_chunk` lines above it. You can prove the turn finished, but the plan is gone.

## A quick reference

- **`initialize`**: Sent by: App; What it does: Says hello and agrees on a version and features
- **`session/new`**: Sent by: App; What it does: Opens a conversation in a folder and gets a session ID
- **`session/prompt`**: Sent by: App; What it does: Sends a question and starts a turn
- **`session/update`**: Sent by: Agent; What it does: Reports progress: actions, answer pieces, reasoning
- **`stopReason`**: Sent by: Agent; What it does: Ends the turn, in the answer to `session/prompt`
- **`session/cancel`**: Sent by: App; What it does: Asks the agent to stop the current turn
- **`session/load`**: Sent by: App; What it does: Reopens an old conversation with the same agent

## What's next

- **1. [Switch the agent](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/01-bridge/README.md)**: How can one app switch between agents?
- **2. This article**: What does the app actually say to the agent, and why doesn't the next agent remember?
- **3. [Lab: one app, three agents](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/README.md)**: Can I try it with real agents?
- **4. [Switch the screen](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md)**: Can I start on my laptop and carry on from my phone?
- **5. [How it's built](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/05-design/README.md)**: How is the lab designed?

---

*Sources: [ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [Transports](https://agentclientprotocol.com/protocol/v1/transports) · [Initialization](https://agentclientprotocol.com/protocol/v1/initialization) · [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup) · [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) · [Tool calls](https://agentclientprotocol.com/protocol/v1/tool-calls) · [Content](https://agentclientprotocol.com/protocol/v1/content) · [Extensibility](https://agentclientprotocol.com/protocol/v1/extensibility) · [JSON-RPC 2.0](https://www.jsonrpc.org/specification)*

---

*Originally published on GitHub as part of [TechTalk](https://github.com/codesniffer/tech-talk). Read the [whole series](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md) or [run the lab](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md) yourself.*
