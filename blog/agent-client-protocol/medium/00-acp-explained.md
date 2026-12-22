# The Agent Client Protocol, Explained: How Code Editors Talk to Any AI Agent

*A complete guide from the Agent Client Protocol series. The full series, diagrams and runnable lab are [on GitHub](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md).*

ACP stands for **Agent Client Protocol**. It is an open standard. It defines how an app talks to an AI agent. The app is often a code editor, like Zed or JetBrains. The agent is a program like Claude Code or Kiro CLI.

You can read this guide without writing code. Each section explains the idea first. Optional "Under the hood" boxes show the exact messages.

## The idea comes from LSP

ACP copies an older idea, the [Language Server Protocol (LSP)](https://microsoft.github.io/language-server-protocol/).

Your editor shows code intelligence. It completes names as you type. It underlines errors. It jumps to a function's definition.

Each language needs its own intelligence. Python, Java and C++ follow different rules.

Before LSP, each editor built this for each language. Ten editors and ten languages meant 100 integrations.

LSP fixed this with one shared protocol. Each language ships one **language server**:

- Pyright serves Python.
- Eclipse JDT LS serves Java.
- clangd serves C++.

Each editor learns LSP once. Then every editor works with every language.

## ACP does the same for agents

AI agents have the same problem today. An agent reads files, edits code and runs commands. You want to use it inside your editor. The editor must show its steps, edits and questions.

Without a standard, each editor connects to each agent separately. Three editors and three agents need nine integrations.

ACP gives them one shared protocol, like LSP. Each agent implements ACP once. Each editor implements ACP once. Now any editor can run any agent.

![Two panels. Without ACP: three editors (Zed, JetBrains, Neovim) each connect to three agents (Claude Code, Gemini CLI, Kiro CLI) with crossing lines, nine custom integrations. With ACP: each editor and each agent connects once to a central ACP bar. Caption: the same idea as LSP, which did this for editors and language tools.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/01-n-by-m.png)

- **Connects**: LSP: Editor and language server; ACP: Editor and AI agent
- **Examples**: LSP: Pyright, JDT LS, clangd; ACP: Claude Code, Gemini CLI, Kiro CLI
- **Gives you**: LSP: Completion, errors, go to definition; ACP: Plans, edits, commands, answers
- **Runs as**: LSP: A child process of the editor; ACP: A child process of the editor
- **Messages**: LSP: JSON-RPC; ACP: JSON-RPC

[Zed](https://zed.dev/docs/ai/external-agents) started ACP. [JetBrains](https://www.jetbrains.com/help/ai-assistant/acp.html) adopted it. The official lists now name 20 editors. They also list over 50 agents.

## Where ACP sits

ACP has two roles:

- The **client** is what you look at. It's usually an editor. It can also be a chat app or a phone app.
- The **agent** does the work. The client starts it as a child process.

![An editor box (chat panel, diff review, terminal, open files, permission prompts) and an agent box (plans the work, calls the model, reads, edits and runs, reports each step, asks before risky steps) joined by a mint ACP box: JSON-RPC 2.0 over stdio, agent is a child process. Below the editor is the project folder, the cwd of each session. Below the agent are its AI model, with its own sign-in, and MCP servers for tools and data. A dashed arrow shows the agent can also open project files itself. Caption: ACP links editor and agent. MCP links the agent to tools.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/02-where-acp-sits.png)

Three points stand out in this picture:

1. **ACP doesn't carry model traffic.** The agent calls its AI model with its own sign-in. The editor never sees an API key.
2. **ACP isn't MCP.** The [Model Context Protocol](https://modelcontextprotocol.io/) links an agent to tools and data. ACP links the agent to your editor. The two work together. The editor can tell the agent which MCP servers to use.
3. **The editor owns the screen.** It decides how plans, diffs and terminals look. The agent only reports what happened.

## Try it in your editor

You can see ACP work without writing code. Zed and JetBrains install agents from the [ACP Registry](https://agentclientprotocol.com/get-started/registry). It takes a few clicks.

**Zed.** Open the Agent Panel. Pick an agent from the registry. Start a thread. To add an agent by hand, list it under `agent_servers` in your settings:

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

**JetBrains IDEs.** Open the AI Chat tool window. Open the mode selector. Choose **Install From ACP Registry**. Custom agents go in `~/.jetbrains/acp.json`. That file uses the same `agent_servers` shape.

Both files hold one key fact: **the command that starts the agent**. Everything after that is ACP.

### The example in this guide

The rest of this guide follows one request. You open the project `~/code/my-app` in Zed. You pick Kiro CLI as the agent. You open `src/date.ts` and type:

> Add a test for `parseDate`.

The next three layers show what happens, step by step.

## Layer 1: the connection

You start a thread. Zed runs the agent's command, `kiro-cli acp`. The agent becomes a child process of Zed.

The two programs talk through standard input and output:

- The editor writes messages to the agent's **stdin**.
- The agent writes messages to its **stdout**.
- Each message is one line of [JSON-RPC 2.0](https://www.jsonrpc.org/specification).
- The agent writes logs to **stderr**, never to stdout.

JSON-RPC has three kinds of message:

- **Request**: Has an `id`? Yes, and expects a reply; Example: "Start a session"
- **Response**: Has an `id`? The same `id` as its request; Example: "Here's the session ID"
- **Notification**: Has an `id`? No, and gets no reply; Example: "I'm reading `date.ts` now"

Both sides send requests. The editor asks the agent to work. The agent asks the editor for help. For example, it asks the editor to show a permission prompt.

### Under the hood: one request, one notification, one response

```json
→ {"jsonrpc":"2.0","id":3,"method":"session/prompt","params":{"sessionId":"sess_7f3a","prompt":[{"type":"text","text":"Add a test for parseDate"}]}}
← {"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"sess_7f3a","update":{"sessionUpdate":"agent_message_chunk","content":{"type":"text","text":"I'll read "}}}}
← {"jsonrpc":"2.0","id":3,"result":{"stopReason":"end_turn"}}
```

The update has no `id`, so it's a notification. The last line has `id` 3. So it answers the request on the first line. Layers 2 and 3 explain these methods.

Stdio is the standard transport today. An HTTP transport for remote agents is [being specified](https://agentclientprotocol.com/protocol/v1/transports).

## Layer 2: setting up a session

The agent is running. Before any work, both sides agree on the basics. This happens once per agent. Then it happens once per chat.

![Five numbered steps. 1 Launch: the editor starts the agent as a child process. 2 initialize: agree on a version, swap capabilities such as fs, terminal, images and loadSession. 3 authenticate: only if the agent lists auth methods. 4 session/new: open a chat in the project folder, with cwd and mcpServers, returning a sessionId. 5 session/prompt: one per message, each one is a turn. Caption: after a turn ends, the session stays open for the next prompt.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/03-lifecycle.png)

**`initialize`** is a handshake. Each side names its protocol version. Each side also lists what it can do. These are its **capabilities**:

- Zed can say: "I can read and write files for you" (`fs`).
- Zed can also say: "I can run commands in my terminal" (`terminal`).
- The agent can say: "You can send me images."
- The agent can also say: "I can reopen old chats" (`loadSession`).

A capability that isn't listed is unsupported. This lets ACP add features safely. Old editors and old agents keep working.

**`authenticate`** runs only if the agent needs it. Most agents reuse the login from their own CLI. So this step is often skipped.

**`session/new`** opens the chat. Zed sends two things:

- `cwd`, the project folder. Here it's `~/code/my-app`.
- `mcpServers`, the MCP servers the agent may use.

The agent replies with a `sessionId`. Every later message for this chat carries it. One agent can hold several sessions. That's how Zed shows several threads at once.

### Under the hood: initialize and session/new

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

The lines are wrapped to fit the page. On the wire, each message is one line.

## Layer 3: one turn

The session is open. Now you send your request. A **turn** starts with your message. It ends when the agent says it's done.

![A sequence between Editor and Agent. The editor sends session/prompt: add a test for parseDate, plus date.ts. The agent sends session/update plan: read, write test, run tests. Then tool_call Read src/date.ts, kind read. Then fs/read_text_file: the editor returns the file, even unsaved edits. Then tool_call Create date.test.ts, kind edit, with a diff. Then session/request_permission: the editor shows Allow or Reject. The editor answers allow_once. The agent sends fs/write_text_file, then terminal/create for npm test in the editor's terminal, then agent_message_chunk: added 3 tests, all pass. Finally the result with stopReason end_turn. Blue arrows: the editor calls the agent. Teal arrows: the agent calls the editor.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/04-turn-in-editor.png)

Read the diagram top to bottom:

1. **The prompt.** `session/prompt` carries your text. Zed can attach `src/date.ts`, because it's open.
2. **The plan.** The agent sends a checklist of steps. Zed shows it and ticks items off.
3. **A tool call.** Each step is a **tool call**. It has a title, a kind and a status. Kinds include `read`, `edit` and `execute`. The status moves from `pending` to `completed` or `failed`.
4. **Reading through the editor.** Zed offered `fs`, so the agent asks Zed for `date.ts`. Zed returns its buffer, including unsaved edits.
5. **A proposed edit.** The next tool call carries a **diff**. Zed shows it in its diff view.
6. **Permission.** The agent asks before writing. Zed shows "Allow once" and "Reject". It sends back your choice.
7. **Writing and running.** Zed writes `date.test.ts` for the agent. Then Zed runs `npm test` in its own terminal. You watch the output there.
8. **The answer.** The reply streams in small **chunks**. Text appears as it's written.
9. **The end.** The response to `session/prompt` finally arrives. It holds only a **stop reason**.

Notice step 9. The final response has no content. Everything you saw came earlier, as updates. An editor must keep those updates.

### What the editor can show

Every progress report is a `session/update` notification. Its `sessionUpdate` field names the kind:

- **`agent_message_chunk`**: The agent's reply, piece by piece
- **`agent_thought_chunk`**: The agent's reasoning, often folded away
- **`plan`**: A checklist of steps and their status
- **`tool_call` / `tool_call_update`**: A step, with its status, output, diff or terminal
- **`available_commands_update`**: Slash commands the agent offers, such as `/review`
- **`current_mode_update`**: The agent's current mode, such as "ask" or "code"

### How a turn ends

- **`end_turn`**: The agent finished
- **`max_tokens`**: The model hit its output limit
- **`max_turn_requests`**: The agent made too many model calls
- **`refusal`**: The agent refused to continue
- **`cancelled`**: You pressed Stop

Pressing **Stop** sends `session/cancel`. It's a notification, so it gets no reply. Zed answers any open permission prompt with `cancelled`. The agent stops and ends the turn with `cancelled`. So every turn ends cleanly.

### Under the hood: a file read, an edit and a permission request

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

`oldText` is `null` because the file is new. Other options are `allow_always` and `reject_always`. Paths in ACP are always absolute.

## Who controls what

The turn showed three places where Zed was in control:

- **Permissions.** The agent asked. Zed chose how to show the question.
- **Files.** Zed offered `fs`, so it saw every read and write.
- **Terminals.** Zed offered `terminal`, so `npm test` ran where you could watch it.

This control has a limit. The agent runs with your user account. It can also open files or run commands itself. Asking first is the agent's choice. So use agents you trust. Keep secrets out of folders they work in.

## Switching agents

Now try a second opinion. Start a new thread in the same window. Pick a different agent. For example:

- Thread 1: Claude Code writes the tests.
- Thread 2: Gemini CLI reviews them.
- Thread 3: Kiro CLI updates the docs.

![One editor window and one project folder, ~/code/my-app with src/date.ts and src/date.test.ts. Three threads: Thread 1 with Claude Code in session A, Thread 2 with Gemini CLI in session B, Thread 3 with Kiro CLI in session C. Each reads and writes the same project folder. Carries over: the editor and its settings, the files in the project. Starts fresh: the chat history, each agent's own session. Caption: write what the next agent needs into a file, such as PLAN.md.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/acp-explained/diagrams/05-switch.png)

Each agent is a separate process. Each one gets its own `session/new`. So:

- **The project carries over.** The new agent works in the same `cwd`. It sees the files the last agent wrote.
- **The conversation doesn't.** ACP has no message to hand over a chat. The new agent knows only the files and your next message.

So keep important context in the project. Use a `PLAN.md`, a test file or a code comment. An editor could add a chat summary to the first prompt. That's the editor's choice, not part of ACP.

To continue an old chat with the **same** agent, use `session/load`. It works if the agent supports it. The agent replays the old chat as updates. Zed then draws the chat again.

## Modes, commands and extensions

A few more parts of ACP appear in everyday use:

- **Modes.** An agent can offer modes, such as "ask" and "code". Zed shows a selector. It switches with `session/set_mode`.
- **Slash commands.** An agent can list commands, such as `/review`. Zed suggests them as you type.
- **Content.** Prompts can carry text, images, audio and files. The agent must accept them in `initialize`. Text is Markdown by default.
- **Extensions.** Either side can add its own messages. Their names start with an underscore. Extra fields go under `_meta`. Kiro CLI sent us 27 messages like `_kiro/mcp/status`. An editor that doesn't know them ignores them.

The [full method list](https://agentclientprotocol.com/protocol/v1/overview) has more optional features. Examples are session lists and session titles. Each one is announced as a capability.

## Run a client yourself

[`mini_client.py`](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/acp-explained/mini_client.py) is a tiny ACP client in 43 lines. It needs only Python. It does what Zed did in Layers 1 to 3:

1. It starts an agent.
2. It sends `initialize` and `session/new` for the current folder.
3. It sends one prompt and approves any permission request.
4. It prints every message in both directions.

First, try the lab's simulator agent. It needs no AI account. From the repository root:

```sh
cd llms/agent-client-protocol/03-hands-on/lab
mkdir -p trip && cp data/saved-places.csv trip/ && cd trip
python3 ../../../acp-explained/mini_client.py "Plan the weekend" -- python3 ../agent.py --ask
```

You'll see the handshake and the session. Then two tool calls and one permission request. Then the reply in chunks, and `stop reason: end_turn`. The simulator writes a file into `trip/`. Git ignores that folder.

Next, try a real agent. Install it and sign in first. Then change only the command after `--`:

```sh
python3 mini_client.py "Describe README.md in one sentence" -- kiro-cli acp
python3 mini_client.py "Describe README.md in one sentence" -- gemini --acp
```

This client doesn't offer `fs` or `terminal`. So real agents read files themselves. A real editor would offer both. It would also draw the updates instead of printing them.

For a bigger project, use an official SDK. It runs the message loop for you. You write only the handlers.

- **TypeScript**: [`@agentclientprotocol/sdk`](https://agentclientprotocol.com/libraries/typescript)
- **Python**: [`agent-client-protocol`](https://agentclientprotocol.com/libraries/python)
- **Rust**: [`agent-client-protocol`](https://agentclientprotocol.com/libraries/rust)
- **Kotlin and Java**: [Kotlin](https://agentclientprotocol.com/libraries/kotlin) and [Java](https://agentclientprotocol.com/libraries/java) libraries

## Cheat sheet

- **`initialize`**: Sent by: Editor; Kind: Request; Purpose: Agree on a version and capabilities
- **`authenticate`**: Sent by: Editor; Kind: Request; Purpose: Sign in, if the agent needs it
- **`session/new`**: Sent by: Editor; Kind: Request; Purpose: Open a chat in a folder
- **`session/load`**: Sent by: Editor; Kind: Request; Purpose: Reopen an old chat, if supported
- **`session/prompt`**: Sent by: Editor; Kind: Request; Purpose: Send a message and start a turn
- **`session/cancel`**: Sent by: Editor; Kind: Notification; Purpose: Stop the current turn
- **`session/set_mode`**: Sent by: Editor; Kind: Request; Purpose: Change the agent's mode
- **`session/update`**: Sent by: Agent; Kind: Notification; Purpose: Report plans, steps and reply chunks
- **`session/request_permission`**: Sent by: Agent; Kind: Request; Purpose: Ask the user before a step
- **`fs/read_text_file`, `fs/write_text_file`**: Sent by: Agent; Kind: Request; Purpose: Read or write through the editor
- **`terminal/create` and friends**: Sent by: Agent; Kind: Request; Purpose: Run a command in the editor's terminal

## Key points

- ACP is to agents what LSP is to languages.
- Each editor and each agent implements ACP once.
- The agent is a child process. They swap JSON-RPC lines over stdio.
- `initialize` and `session/new` set up a chat.
- Each message is a `session/prompt` turn. It ends with a stop reason.
- Progress arrives as `session/update` notifications.
- The editor owns the screen, the prompts, files and terminals.
- Switching agents keeps the files. The chat starts fresh.

## Go further

The [Agent Client Protocol series](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md) tells the same story in five shorter parts. It follows Maya as she plans a weekend trip. It includes a lab where you switch between Claude Code, Codex and Kiro CLI. You can even carry the chat to your phone.

- **1. [Switch the agent](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/01-bridge/README.md)**: How can one app switch between agents?
- **2. [What happens when you switch](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/README.md)**: What does the app actually say to the agent?
- **3. [Lab: one app, three agents](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/README.md)**: Can I try it with real agents?
- **4. [Switch the screen](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md)**: Can I start on my laptop and carry on from my phone?
- **5. [How it's built](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/05-design/README.md)**: How is the lab designed?

---

*Sources: [ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [Protocol overview](https://agentclientprotocol.com/protocol/v1/overview) · [Transports](https://agentclientprotocol.com/protocol/v1/transports) · [Initialization](https://agentclientprotocol.com/protocol/v1/initialization) · [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup) · [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) · [Tool calls](https://agentclientprotocol.com/protocol/v1/tool-calls) · [File system](https://agentclientprotocol.com/protocol/v1/file-system) · [Terminals](https://agentclientprotocol.com/protocol/v1/terminals) · [Session modes](https://agentclientprotocol.com/protocol/v1/session-modes) · [Extensibility](https://agentclientprotocol.com/protocol/v1/extensibility) · [Clients](https://agentclientprotocol.com/get-started/clients) · [Agents](https://agentclientprotocol.com/get-started/agents) · [Zed external agents](https://zed.dev/docs/ai/external-agents) · [JetBrains ACP](https://www.jetbrains.com/help/ai-assistant/acp.html)*

---

*Originally published on GitHub as part of [TechTalk](https://github.com/codesniffer/tech-talk). Read the [whole series](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md) or [run the lab](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md) yourself.*
