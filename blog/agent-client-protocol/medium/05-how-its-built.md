# How the ACP Lab Is Built: Design Notes

*Part 5 of 5 in the Agent Client Protocol series. The full series, diagrams and runnable lab are [on GitHub](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md).*

In Parts 3 and 4 you ran a small relay, switched agents in one trip folder, and carried a chat from your laptop to your phone. This part opens the box. It describes what each piece does, how the pieces talk, and why the code makes the choices it does.

The design has two halves. The [high-level design](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/05-design/README.md#high-level-design) gives one section to each piece: the two browsers, the Python relay, the agents and the trip folder. The [low-level design](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/05-design/README.md#low-level-design) goes into the relay's state, its routes, its rules for races and failures, and the tests that check them. Every file named here is in the [lab folder](https://github.com/codesniffer/tech-talk/tree/main/llms/agent-client-protocol/03-hands-on/lab).

---

## High-level design

![A laptop browser and a phone browser connect to one Python relay, over HTTP on 127.0.0.1:8765 and over HTTPS on port 8766 after pairing. The relay talks ACP over stdio to four kinds of agent: the simulator, Claude Code through claude-agent-acp, Codex through codex-acp, and Kiro CLI through kiro-cli acp. All four work in one shared trip folder. The three real agents also call their model provider with the CLI's own login.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/05-design/diagrams/01-system.png)

The lab has one rule that shapes everything else: **the relay owns the conversation, and screens only look at it.** A browser never talks to an agent. It sends requests to the relay and draws whatever the relay says the chat looks like now. That's why closing a tab can't lose a chat or a question.

- **Laptop browser**: File: `index.html`; Runs where: Your computer; Talks to: Relay, HTTP + WebSocket on `127.0.0.1:8765`; Holds: Nothing that matters. It can be closed at any time.
- **Phone browser**: File: `index.html` (same file); Runs where: Your phone; Talks to: Relay, HTTPS + WSS on port `8766`, after pairing; Holds: Nothing that matters.
- **Python relay**: File: `bridge.py`, `pairing.py`; Runs where: Your computer; Talks to: Every screen; one agent process per chat; Holds: All chat state, in memory
- **Simulator agent**: File: `agent.py`; Runs where: A child process of the relay; Talks to: The relay, over stdio; Holds: Its own session's memory
- **Claude Code**: File: `claude-agent-acp` adapter + Claude Code; Runs where: A child process of the relay; Talks to: The relay over stdio; Anthropic through the CLI's login; Holds: The agent's own session
- **Codex**: File: `codex-acp` adapter + Codex CLI; Runs where: A child process of the relay; Talks to: The relay over stdio; OpenAI through the CLI's login; Holds: The agent's own session
- **Kiro CLI**: File: `kiro-cli acp`, no adapter; Runs where: A child process of the relay; Talks to: The relay over stdio; Kiro through the CLI's login; Holds: The agent's own session
- **Trip folder**: File: `lab/trip`, or `--folder PATH`; Runs where: Your computer; Talks to: Every agent, as its working folder; Holds: `saved-places.csv`, `dhaka-plan.docx`

### Laptop browser

The trip planner page is one HTML file with plain JavaScript and no framework. It does three jobs:

1. **Sign in with the private link.** The relay prints a link such as `http://127.0.0.1:8765/#<token>`. The token sits after `#`, so the browser never sends it in a request line. The page copies it into `sessionStorage` and then removes it from the address bar.
2. **Listen.** It opens a WebSocket to `/events` and sends the token as its first message. From then on, every message is a full snapshot: the trip folder, its files and every chat. The page redraws from the snapshot. It never patches its own copy, so it can't drift out of step.
3. **Act.** Buttons become `POST` requests: `/new`, `/run`, `/decide`, `/cancel` and `/close`, each with `Authorization: Bearer <token>`.

If the socket drops, the page shows "Reconnecting…" and tries again after 1.5 seconds. Unsent text is kept per chat, so switching chats doesn't erase a half-written message.

### Phone browser

The phone loads the **same** `index.html` from a second listener that the relay opens only while you pair. The page notices it was loaded over HTTPS and switches to phone mode. There is no separate phone app and no SSH.

Pairing grants the phone a secret of its own. The phone never sees the laptop token. Its secret stops working when you disconnect or after one hour, whichever comes first. The [pairing section](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/05-design/README.md#pairing-a-phone) shows the steps, and [Part 4](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md) walks through them with screenshots.

Over Wi-Fi the listener uses a temporary self-signed certificate, valid for one day. The page shows its SHA-256 fingerprint so you can compare it. With Tailscale Serve, the listener binds only to loopback and Tailscale provides the certificate.

### Python relay

The relay is an [aiohttp](https://docs.aiohttp.org/) server, started by `python bridge.py`. It is an **ACP client**: it starts each agent, sends it [`initialize` and `session/new`](https://agentclientprotocol.com/protocol/v1/session-setup), and then forwards prompts and answers. Toward the screens it is a small web server.

Inside, it keeps one `Workspace` for the whole lab and one `Bridge` for each chat. Each `Bridge` owns exactly one agent process and one ACP session. Two chats share the trip folder, but never an agent, a session or a pending question. That split is the whole idea of [Part 1](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/01-bridge/README.md): switch the agent, keep the work. The [low-level design](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/05-design/README.md#inside-the-relay) explains each field.

`pairing.py` is a separate class because it controls a second network listener with its own lifetime. The relay creates it, and it reuses the relay's routes for the phone.

### Agents and their CLIs

The relay starts every agent the same way: a child process whose standard input and output carry ACP messages, one JSON object per line ([JSON-RPC 2.0](https://www.jsonrpc.org/specification)). What runs behind that pipe differs.

- **Simulator (`agent.py`).** About 200 lines of Python that never call a model. It plans from `saved-places.csv`, writes `dhaka-plan.docx` with only the standard library, reads that file back to swap two days, and remembers only what was said in its own session. It writes without asking, like most real agents. With `--ask`, which the tests use, it sends `session/request_permission` before every write. It exists so the lab works without any account, and so tests get the same answer every time.
- **Claude Code.** The relay runs [`claude-agent-acp`](https://www.npmjs.com/package/@agentclientprotocol/claude-agent-acp/v/0.118.1), which drives [Claude Code](https://code.claude.com/docs/en/quickstart) with the login created by `claude auth login`.
- **Codex.** The relay runs [`codex-acp`](https://www.npmjs.com/package/@agentclientprotocol/codex-acp/v/2.16.1). The adapter translates ACP into calls to the [Codex CLI](https://developers.openai.com/codex/cli/) agent and uses the login created by `codex login`.
- **Kiro CLI.** Kiro speaks ACP itself, so the relay runs [`kiro-cli acp`](https://kiro.dev/docs/cli/acp/) directly, with the login created by `kiro-cli login`. It also sends notifications whose names start with `_kiro/`. ACP reserves the underscore for extensions, and the relay ignores the ones it doesn't know.

For Claude Code and Codex, the relay prefers an adapter already installed on your `PATH`. Otherwise it fetches the pinned version with `npx --yes --ignore-scripts`, which skips install scripts.

The relay tells every agent `clientCapabilities: {}`. In ACP terms, the client offers no file or terminal services, so **the agent reads and writes files itself** in its working folder. That's why a real agent can save without asking: it already has access, and asking is its own choice. Part 3 showed this with all three real agents. Kiro CLI did ask once, in Part 4, and the relay showed its question on every screen.

### The trip folder

Every chat uses one folder as its working folder (`cwd`): `lab/trip` by default, or the path given with `--folder`. On first start the relay creates it with a copy of `saved-places.csv`. It is not deleted when the lab stops, so the next run picks up the same plan. Delete it to start over.

Sharing the folder is what lets the next agent continue the work. In Part 3, Codex read the plan Claude Code wrote, and Kiro CLI read Codex's version. Each agent's chat history stays in its own session.

A working folder is **not** a sandbox. A real agent with shell access can reach anything your user account can. In Part 3, Claude Code and Kiro CLI both wrote files to `/tmp`, outside the trip folder. That's why the lab asks for a restricted test environment.

---

## Low-level design

### Inside the relay

![The relay's layers. An aiohttp app with an auth middleware sits on top. Below it, one Workspace holds the trip folder, the token, a map of chat keys to Bridges and one queue per open screen, and builds the snapshot. Each Bridge holds an agent process, pending requests, the current turn, pending decisions, the last messageId and the chat state. Both agents get the same cwd but a session of their own.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/05-design/diagrams/02-relay.png)

**Workspace** (one per lab run)

- **`folder`**: The trip folder, shared by every chat.
- **`token`**: 32 random bytes, URL-safe. The laptop's only credential.
- **`chats`**: Chat key (16 hex characters) → `Bridge`. At most eight.
- **`screens`**: One queue per connected WebSocket, shared by every `Bridge`.

**Bridge** (one per chat)

- **`proc`**: The agent child process, with a 4 MiB line limit on its output.
- **`pending`**: Request id → future, for requests the relay is waiting on (`initialize`, `session/new` and the start-up check).
- **`turn`**: The id of the running `session/prompt`, or nothing. One turn at a time per chat.
- **`state["decisions"]`**: Random key → a permission request the agent is waiting on.
- **`message`, `split`**: The last `messageId`, and whether a tool call arrived since. Either one starts a new paragraph in the answer.
- **`state`**: What screens see: agent name and version, session ID, status, title, history, streamed text, tool calls and the last 60 message labels.

Request ids are simple numbers. Ids 1 to 3 are used at start-up, and prompts count up from 7. The agent numbers its own requests separately: Kiro CLI's first permission request was `#1`, and the simulator with `--ask` starts above 90. The relay never mixes the two, because a reply to the relay has no `method`, and a request from the agent always has one.

### Routes

- **`GET /`**: Who calls it: Any screen; Body: —; What happens: Serves `index.html`. No token needed.
- **`GET /events`**: Who calls it: Any screen; Body: First message: the token; What happens: WebSocket. Sends a full snapshot now and after every change.
- **`GET /sessions`**: Who calls it: Tests, scripts; Body: —; What happens: The same snapshot as JSON: `folder`, `files` and `chats`.
- **`POST /new`**: Who calls it: A screen; Body: `mode` (`sim`, `claude`, `codex`, `kiro`), `confirm`, `ask`; What happens: Creates a chat. Live modes need `confirm: true`. `ask: true` makes the simulator ask before writing.
- **`POST /run`**: Who calls it: A screen; Body: `key`, `prompt` (1–8,000 characters); What happens: Starts a turn. Returns 409 if one is already running.
- **`POST /decide`**: Who calls it: A screen; Body: `key`, `decision`, `choice`; What happens: Answers one permission request.
- **`POST /cancel`**: Who calls it: A screen; Body: `key`; What happens: Cancels the running turn.
- **`POST /close`**: Who calls it: A screen; Body: `key`; What happens: Ends an idle chat on every screen.
- **`POST /start`, `/approve`, `/stop`, `/status`**: Who calls it: Laptop only; Body: varies; What happens: Controls phone pairing.
- **`POST /pair`**: Who calls it: Phone only; Body: `ticket` or `secret`; What happens: Redeems the invitation, then polls for approval.

Every request passes one middleware first:

- **Host check.** The laptop listener accepts only `127.0.0.1:8765` or `localhost:8765`. The phone listener accepts only its own host. This blocks [DNS rebinding](https://en.wikipedia.org/wiki/DNS_rebinding).
- **Bearer token** on every route except `/`, `/events` and `/pair`. Tokens are compared in constant time.
- **Origin check** on `/events` and `/pair`. A page from another site can't open the socket.
- **Response headers.** `Cache-Control: no-store` and `X-Frame-Options: DENY` on every reply. Request bodies are capped at 64 KB.

### A turn where the agent asks

Most turns have no question: the agent sends updates and then ends the turn, as in [Part 2](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/README.md#one-question-one-turn). This one, from a real Kiro CLI run in Part 4, shows the harder case.

![A sequence with four columns: laptop, relay, Kiro CLI and phone. The laptop posts /run. The relay sends session/prompt #7. Kiro sends a tool call, then request_permission #1. The relay sends a Needs review snapshot to both screens. The phone posts /decide with accept. The relay answers #1. Kiro reports the tool call completed and ends turn #7. Both screens get a Complete snapshot.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/05-design/diagrams/03-turn.png)

Messages from the agent go through one function, `dispatch`, which sorts them into four cases:

1. **A reply to a pending request** completes its future.
2. **A reply to the running turn** ends the turn. The stop reason (`end_turn`, `cancelled`, …) becomes the chat status, and the streamed text becomes the answer in history.
3. **`session/request_permission`** becomes a decision card with a new random key. If no turn is running, or the start-up check is running, the relay answers `cancelled` at once.
4. **`session/update`** adds text chunks to the reply and merges tool-call updates by `toolCallId`. A new `messageId`, or a tool call between two chunks, starts a new paragraph, so "…same name.I found…" can't happen. Updates for another session, or after a cancel, are ignored.

Any other request from the agent gets JSON-RPC error `-32601` ("Unsupported method"). That matches the empty `clientCapabilities`. Any other notification, such as Kiro's `_kiro/` messages, is ignored.

### Races and stale answers

Two screens can press different buttons on the same card. `decide` checks the key and removes it with no `await` in between. Python's event loop runs one callback at a time, so exactly one request wins. The other gets **409**, and the agent receives exactly one answer. `check_api.py` sends both answers at the same moment to prove this.

A screen can also hold an old card after the turn has moved on. The key is then gone, so the same 409 applies. A key from another chat doesn't exist in this chat either, so it can't answer the wrong agent.

### Snapshots, not events

Each screen has a queue that holds at most one item. A change in any chat calls `publish`, which puts a "something changed" mark in every queue that is empty. Each socket's sender takes the mark and sends a **fresh full snapshot**.

A slow phone therefore never builds a backlog. It just gets the latest state on its next send. The cost is sending the whole state each time. With at most eight chats and 60 log lines each, that stays small.

Chats still running their start-up check are left out of snapshots, so a half-started chat never appears on a screen.

### Cancelling and failures

**Cancel.**
- The relay sends `session/cancel`.
- It answers every open permission request with `cancelled`.
- It marks unfinished tool calls as cancelled.
- The agent then ends the turn with the `cancelled` stop reason.

**Agent exits.**
- Every pending future fails, and open decisions are cleared.
- The status becomes "Disconnected · restart the lab". New prompts get 409.

**Start-up check (live agents only).** A working handshake does not prove the model is reachable, so the relay sends one more prompt: *"No tools. Reply with exactly ACP_OK."* The chat opens only if the reply ends with `ACP_OK` and the stop reason is `end_turn`. Some agents print a notice first, such as a model fallback, so the check doesn't demand an exact match. If it fails, the relay closes that agent, keeps every other chat, and shows a hint (install Node.js, or run the CLI's login command). The check prompt stays in the agent's session, which is why every real agent in Part 3 answered "What did I ask you before?" with `ACP_OK`.

**Closing the lab.** The relay closes each agent's input and waits 2 seconds. If the agent is still running, it sends terminate and waits 3 more seconds, then kills it.

### Limits and timers

- **Open chats**: Value: 8; Where: `Workspace.create`
- **Prompt length**: Value: 1–8,000 characters; Where: `/run`
- **Request body**: Value: 64 KB; Where: aiohttp `client_max_size`
- **Wait for one agent reply**: Value: 60 s; Where: `Bridge.call`
- **Whole chat start-up**: Value: 100 s; Where: `Workspace.create`
- **Token after opening a socket**: Value: 5 s; Where: `/events`
- **WebSocket heartbeat**: Value: 15 s; Where: `/events`
- **Message log per chat**: Value: last 60 lines; Where: `Bridge.log`
- **Phone invitation**: Value: 120 s; Where: `Pairing`
- **Paired phone**: Value: 1 hour; Where: `Pairing`
- **Phone certificate**: Value: 1 day; Where: `tls_for`

### Pairing a phone

![Four states in a row: off, invited, pending and connected. The laptop's /start moves off to invited, which shows a QR code for 120 seconds. The phone's /pair with the ticket moves invited to pending, which shows six digits. The laptop's /approve moves pending to connected, which lasts one hour. /stop or a timeout returns to off, closes the listener and closes phone sockets with code 1008.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/05-design/diagrams/04-pairing.png)

1. **Start.** You choose a private Wi-Fi address (10.x, 172.16–31.x or 192.168.x) or a `*.ts.net` Tailscale name. The relay opens port 8766 and makes a QR code for `https://<host>/#pair=<ticket>`.
2. **Redeem.** The phone posts the ticket once. The ticket is then deleted, so the same QR code can't be used twice. The phone receives a six-digit code and a secret.
3. **Approve.** Both screens show the six digits. You approve on the computer only if they match. This stops someone else on the network who scanned the code first.
4. **Use.** The phone polls `/pair` with its secret until the computer approves, then uses the secret as its token.
5. **Stop.** Disconnecting, or a timer running out, closes the listener and every phone socket with code 1008. The page tells the user to scan a new code.

Pairing actions on the computer share one lock, so a double click can't start two listeners.

### Tests

- **A plan reads the CSV and writes a real `.docx`, with two completed tool calls**: Test: `test_lab.py · test_plan_writes_the_file`; Agent: Simulator
- **A swap reads the plan back from the folder**: Test: `test_lab.py · test_swap_reads_the_plan_from_the_folder`; Agent: Simulator
- **Each session remembers only its own messages**: Test: `test_lab.py · test_memory_is_per_session`; Agent: Simulator
- **A changed CSV changes the plan (closed days, repeats)**: Test: `test_lab.py · test_changed_places`; Agent: Simulator
- **Unknown requests get help; cancel needs a running turn**: Test: `test_lab.py · test_busy_and_cancel`; Agent: Simulator
- **Allow writes, an unknown choice and a second answer are refused, cancel voids the card, reject writes nothing**: Test: `test_lab.py · test_approve_reject_and_late_answer`; Agent: Simulator with `--ask`
- **A new `messageId` or a tool call starts a new paragraph**: Test: `test_lab.py · test_new_message_starts_a_new_paragraph`; Agent: —
- **A second chat sees the first chat's files but not its messages**: Test: `test_lab.py · test_second_agent_sees_files_not_chat`; Agent: Two simulators
- **A handshake alone doesn't open a live chat; a notice before `ACP_OK` does, for Claude Code, Codex and Kiro modes**: Test: `test_lab.py · test_handshake_alone_is_not_enough`; Agent: Fake adapter
- **Invite → pending → connected → stop**: Test: `test_pairing.py · test_lifecycle`; Agent: —
- **Token required, live mode needs confirmation, shared folder in the snapshot, chats isolated, one of two answers wins**: Test: `check_api.py`; Agent: Simulator

Run them from the lab folder with `python -m unittest` and `python check_api.py`. All of them use the simulator or a fake adapter, so they need no account and cost nothing.

---

## What this design leaves out

The lab is a teaching tool, and some choices keep it small on purpose:

- **Memory only.** A restart forgets every chat, though the trip folder stays. A real relay would store sessions and could replay history with [`session/load`](https://agentclientprotocol.com/protocol/v1/session-setup).
- **No file locking.** Two chats can write `dhaka-plan.docx` at the same time, and the last write wins. The lab runs one turn per chat, and you usually use one agent at a time, but a production app would lock the file or give each agent a copy.
- **No hand-over recap.** The next agent learns only from the files and your new message. An app could add a summary of the last chat to the first prompt, as Part 2 describes.
- **One user.** Anyone with the token is you. There are no accounts or roles.
- **No sandbox.** Agents run with your permissions. A production relay would run each agent in a container or a separate user account.
- **No client file services.** Because the relay offers no `fs` capability, it can't show a file change or ask about it before the agent writes. It sees only what the agent chooses to report.

Each of these is a good next project.

---

## The series

- **1. [Switch the agent](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/01-bridge/README.md)**: How can one app switch between agents?
- **2. [What happens when you switch](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/README.md)**: What does the app actually say to the agent, and why doesn't the next agent remember?
- **3. [Lab: one app, three agents](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/README.md)**: Can I try it with real agents?
- **4. [Switch the screen](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md)**: Can I start on my laptop and carry on from my phone?
- **5. This article**: How is the lab designed?

[Back to Part 4](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md) · [Open the lab](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md) · [Browse the series](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md)

---

*Originally published on GitHub as part of [TechTalk](https://github.com/codesniffer/tech-talk). Read the [whole series](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md) or [run the lab](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md) yourself.*
