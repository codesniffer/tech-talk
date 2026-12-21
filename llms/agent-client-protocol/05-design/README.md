# How the ACP Lab Is Built

**Part 5 of 5 · Design notes · For readers who finished Parts 3 and 4 · 15 min · 4 figures**

[Part 1 · Switch the agent](../01-bridge/README.md) | [Part 2 · What happens when you switch](../02-protocol/README.md) | [Part 3 · Lab: one app, three agents](../03-hands-on/README.md) | [Part 4 · Switch the screen](../04-screens/README.md) | **Part 5 · Design**

In Parts 3 and 4 you ran a small relay, switched agents in one trip folder, and carried a chat from your laptop to your phone. This part opens the box. It describes what each piece does, how the pieces talk, and why the code makes the choices it does.

The design has two halves. The [high-level design](#high-level-design) gives one section to each piece: the two browsers, the Python relay, the agents and the files. The [low-level design](#low-level-design) goes into the relay's state, its routes, its rules for races and failures, and the tests that check them. Every file named here is in the [lab folder](../03-hands-on/lab/).

---

## High-level design

<p align="center"><img src="diagrams/01-system.png" width="560" alt="Five layers. A desktop browser and a phone browser at the top connect to one Python relay. The relay talks ACP over standard input and output to three kinds of agent: the simulator, codex-acp and claude-agent-acp. The simulator works only on the chat folder. The two real adapters also reach a model provider through the CLI&#x27;s own login."></p>

The lab has one rule that shapes everything else: **the relay owns the conversation, and screens only look at it.** A browser never talks to an agent. It sends requests to the relay and draws whatever the relay says the chat looks like now. That's why closing a tab can't lose a question.

| Piece | File | Runs where | Talks to | Holds |
| --- | --- | --- | --- | --- |
| Desktop browser | `index.html` | Your computer | Relay, HTTP + WebSocket on `127.0.0.1:8765` | Nothing that matters. It can be closed at any time. |
| Phone browser | `index.html` (same file) | Your phone | Relay, HTTPS + WSS on port `8766`, after pairing | Nothing that matters. |
| Python relay | `bridge.py`, `pairing.py` | Your computer | Every screen; one agent process per chat | All chat state, in memory |
| Simulator agent | `agent.py` | A child process of the relay | The relay, over stdio | One scripted session |
| Codex | `codex-acp` adapter + Codex CLI | A child process of the relay | The relay over stdio; OpenAI through the CLI's login | The agent's own session |
| Claude Code | `claude-agent-acp` adapter + Claude Code | A child process of the relay | The relay over stdio; Anthropic through the CLI's login | The agent's own session |
| Chat folder | a temporary folder per chat | Your computer | The agent working in it | `saved-places.csv`, `dhaka-plan.docx` |

### Desktop browser

The dashboard is one HTML file with plain JavaScript and no framework. It does three jobs:

1. **Sign in with the private link.** The relay prints a link such as `http://127.0.0.1:8765/#<token>`. The token sits after `#`, so the browser never sends it in a request line. The page copies it into `sessionStorage` and then removes it from the address bar.
2. **Listen.** It opens a WebSocket to `/events` and sends the token as its first message. From then on, every message is a full snapshot of all chats. The page redraws from the snapshot. It never patches its own copy, so it can't drift out of step.
3. **Act.** Buttons become `POST` requests: `/new`, `/run`, `/decide`, `/cancel` and `/close`, each with `Authorization: Bearer <token>`.

If the socket drops, the page shows "Reconnecting…" and tries again after 1.5 seconds. Unsent text is kept per chat, so switching chats doesn't erase a half-written message.

### Phone browser

The phone loads the **same** `index.html` from a second listener that the relay opens only while you pair. The page notices it was loaded over HTTPS and switches to phone mode. There is no separate phone app and no SSH.

Pairing grants the phone a secret of its own. The phone never sees the desktop token. Its secret stops working when you disconnect or after one hour, whichever comes first. The [pairing section](#pairing-a-phone) shows the steps.

Over Wi-Fi the listener uses a temporary self-signed certificate, valid for one day. The page shows its SHA-256 fingerprint so you can compare it. With Tailscale Serve, the listener binds only to loopback and Tailscale provides the certificate.

### Python relay

The relay is an [aiohttp](https://docs.aiohttp.org/) server, started by `python bridge.py`. It is an **ACP client**: it starts each agent, sends it [`initialize` and `session/new`](https://agentclientprotocol.com/protocol/v1/session-setup), and then forwards prompts and answers. Toward the screens it is a small web server.

Inside, it keeps one `Workspace` for the whole lab and one `Bridge` for each chat. Each `Bridge` owns exactly one agent process. Two chats never share an agent, a folder or a pending question. The [low-level design](#inside-the-relay) explains each field.

`pairing.py` is a separate class because it controls a second network listener with its own lifetime. The relay creates it, and it reuses the relay's routes for the phone.

### Agents and their CLIs

The relay starts every agent the same way: a child process whose standard input and output carry ACP messages, one JSON object per line ([JSON-RPC 2.0](https://www.jsonrpc.org/specification)). What runs behind that pipe differs.

- **Simulator (`agent.py`).** About 100 lines of Python. It always asks for permission before it saves, it never calls a model, and it writes `dhaka-plan.docx` using only the standard library. It exists so the lab works without any account, and so tests get the same answer every time.
- **Codex.** The relay runs [`codex-acp`](https://www.npmjs.com/package/@agentclientprotocol/codex-acp/v/2.16.1). The adapter translates ACP into calls to the [Codex CLI](https://developers.openai.com/codex/cli/) agent and uses the login created by `codex login`.
- **Claude Code.** The relay runs [`claude-agent-acp`](https://www.npmjs.com/package/@agentclientprotocol/claude-agent-acp/v/0.118.1), which drives [Claude Code](https://code.claude.com/docs/en/quickstart) with the login created by `claude auth login`.

The relay prefers an adapter already installed on your `PATH`. Otherwise it fetches the pinned version with `npx --yes --ignore-scripts`, which skips install scripts.

The relay tells every agent `clientCapabilities: {}`. In ACP terms, the client offers no file or terminal services, so **the agent reads and writes files itself** in its working folder. That's why a real agent can save without asking: it already has access, and asking is its own choice. Part 3 showed this with Codex and Claude Code.

### Files on disk

When the lab starts, it creates one temporary folder. Each chat gets a subfolder named after its random chat key, with a fresh copy of `saved-places.csv`. That subfolder becomes the agent's working folder (`cwd`). The whole temporary folder is deleted when the relay stops.

A working folder is **not** a sandbox. A real agent with shell access can reach anything your user account can. That's why Part 3 asks for a restricted test environment.

---

## Low-level design

### Inside the relay

<p align="center"><img src="diagrams/02-relay.png" width="560" alt="The relay&#x27;s layers. An aiohttp app with an auth middleware sits on top. Below it, one Workspace holds the token, a map of chat keys to Bridges, and one queue per open screen. Each Bridge holds an agent process, pending requests, the current turn, pending decisions and the chat state."></p>

**Workspace** (one per lab run)

| Field | Meaning |
| --- | --- |
| `token` | 32 random bytes, URL-safe. The desktop's only credential. |
| `chats` | Chat key (16 hex characters) → `Bridge`. At most eight. |
| `screens` | One queue per connected WebSocket, shared by every `Bridge`. |

**Bridge** (one per chat)

| Field | Meaning |
| --- | --- |
| `proc` | The agent child process, with a 4 MiB line limit on its output. |
| `pending` | Request id → future, for requests the relay is waiting on (`initialize`, `session/new` and the start-up check). |
| `turn` | The id of the running `session/prompt`, or nothing. One turn at a time per chat. |
| `state["decisions"]` | Random key → a permission request the agent is waiting on. |
| `state` | What screens see: status, title, history, streamed text, tool calls and the last 60 message labels. |

Request ids are simple numbers. Ids 1 to 3 are used at start-up, and prompts count up from 7. The simulator numbers its own permission requests from 91, so `#91` in the log is always the agent's question, never a prompt.

### Routes

| Route | Who calls it | Body | What happens |
| --- | --- | --- | --- |
| `GET /` | Any screen | — | Serves `index.html`. No token needed. |
| `GET /events` | Any screen | First message: the token | WebSocket. Sends a full snapshot now and after every change. |
| `GET /sessions` | Tests, scripts | — | The same snapshot as JSON. |
| `POST /new` | A screen | `mode`, `confirm` | Creates a chat. Live modes need `confirm: true`. |
| `POST /run` | A screen | `key`, `prompt` (1–8,000 characters) | Starts a turn. Returns 409 if one is already running. |
| `POST /decide` | A screen | `key`, `decision`, `choice` | Answers one permission request. |
| `POST /cancel` | A screen | `key` | Cancels the running turn. |
| `POST /close` | A screen | `key` | Ends an idle chat on every screen. |
| `POST /start`, `/approve`, `/stop`, `/status` | Desktop only | varies | Controls phone pairing. |
| `POST /pair` | Phone only | `ticket` or `secret` | Redeems the invitation, then polls for approval. |

Every request passes one middleware first:

- **Host check.** The desktop listener accepts only `127.0.0.1:8765` or `localhost:8765`. The phone listener accepts only its own host. This blocks [DNS rebinding](https://en.wikipedia.org/wiki/DNS_rebinding).
- **Bearer token** on every route except `/`, `/events` and `/pair`. Tokens are compared in constant time.
- **Origin check** on `/events` and `/pair`. A page from another site can't open the socket.
- **Response headers.** `Cache-Control: no-store` and `X-Frame-Options: DENY` on every reply. Request bodies are capped at 64 KB.

### One turn with an approval

<p align="center"><img src="diagrams/03-turn.png" width="560" alt="A sequence diagram with four columns: desktop, relay, agent and phone. The desktop posts /run. The relay sends session/prompt #7. The agent sends a tool call, then request_permission #91. The relay sends a &quot;Needs review&quot; snapshot to both screens. The phone posts /decide. The relay answers #91. The agent writes the file, reports the tool call completed and ends turn #7. Both screens get a &quot;Complete&quot; snapshot."></p>

Messages from the agent go through one function, `dispatch`, which sorts them into four cases:

1. **A reply to a pending request** completes its future.
2. **A reply to the running turn** ends the turn. The stop reason (`end_turn`, `cancelled`, …) becomes the chat status, and the streamed text becomes the answer in history.
3. **`session/request_permission`** becomes a decision card with a new random key. If no turn is running, or the start-up check is running, the relay answers `cancelled` at once.
4. **`session/update`** adds text chunks to the reply and merges tool-call updates by `toolCallId`. Updates for another session, or after a cancel, are ignored.

Any other request from the agent gets JSON-RPC error `-32601` ("Unsupported method"). That matches the empty `clientCapabilities`.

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

**Start-up check (live agents only).** A working handshake does not prove the model is reachable, so the relay sends one more prompt: *"No tools. Reply with exactly ACP_OK."* The chat opens only if the reply ends with `ACP_OK` and the stop reason is `end_turn`. Some agents print a notice first, such as a model fallback, so the check doesn't demand an exact match. If it fails, the relay closes that agent, keeps every other chat, and shows a hint (install Node.js, or run the CLI's login command).

**Closing the lab.** The relay closes each agent's input and waits 2 seconds. If the agent is still running, it sends terminate and waits 3 more seconds, then kills it.

### Limits and timers

| Limit | Value | Where |
| --- | --- | --- |
| Open chats | 8 | `Workspace.create` |
| Prompt length | 1–8,000 characters | `/run` |
| Request body | 64 KB | aiohttp `client_max_size` |
| Wait for one agent reply | 60 s | `Bridge.call` |
| Whole chat start-up | 100 s | `Workspace.create` |
| Token after opening a socket | 5 s | `/events` |
| WebSocket heartbeat | 15 s | `/events` |
| Message log per chat | last 60 lines | `Bridge.log` |
| Stall exercise | 4 s, then cancel | `--stall` |
| Phone invitation | 120 s | `Pairing` |
| Paired phone | 1 hour | `Pairing` |
| Phone certificate | 1 day | `tls_for` |

### Pairing a phone

<p align="center"><img src="diagrams/04-pairing.png" width="560" alt="Four states in a row: off, invited, pending and connected. The computer&#x27;s POST /start moves off to invited, which shows a QR code for 120 seconds. The phone&#x27;s POST /pair with the ticket moves invited to pending, which shows six digits. The computer&#x27;s POST /approve moves pending to connected, which lasts one hour. POST /stop or a timeout returns to off, closes the listener and closes phone sockets with code 1008."></p>

1. **Start.** You choose a private Wi-Fi address (10.x, 172.16–31.x or 192.168.x) or a `*.ts.net` Tailscale name. The relay opens port 8766 and makes a QR code for `https://<host>/#pair=<ticket>`.
2. **Redeem.** The phone posts the ticket once. The ticket is then deleted, so the same QR code can't be used twice. The phone receives a six-digit code and a secret.
3. **Approve.** Both screens show the six digits. You approve on the computer only if they match. This stops someone else on the network who scanned the code first.
4. **Use.** The phone polls `/pair` with its secret until the computer approves, then uses the secret as its token.
5. **Stop.** Disconnecting, or a timer running out, closes the listener and every phone socket with code 1008. The page tells the user to scan a new code.

Pairing actions on the computer share one lock, so a double click can't start two listeners.

### Tests

| Behaviour | Test | Agent |
| --- | --- | --- |
| Allow saves a real `.docx`; an unknown choice and a second answer are refused | `test_lab.py · test_approval` | Simulator |
| Cancel ends the turn and voids the old card; reject writes nothing | `test_lab.py · test_cancel_and_reject` | Simulator |
| A changed CSV changes the plan (closed days, repeats, swap) | `test_lab.py · test_changed_places` | Simulator |
| A withheld approval is cancelled after 4 s | `test_lab.py · test_bounded_stall` | Simulator |
| A handshake alone doesn't open a live chat; a notice before `ACP_OK` does | `test_lab.py · test_handshake_alone_is_not_enough` | Fake adapter |
| Invite → pending → connected → stop | `test_pairing.py · test_lifecycle` | — |
| Token required, live mode needs confirmation, chats isolated, one of two answers wins | `check_api.py` | Simulator |

Run them from the lab folder with `python -m unittest` and `python check_api.py`. All of them use the simulator or a fake adapter, so they need no account and cost nothing.

---

## What this design leaves out

The lab is a teaching tool, and some choices keep it small on purpose:

- **Memory only.** A restart forgets every chat. A real relay would store sessions and could replay history with [`session/load`](https://agentclientprotocol.com/protocol/v1/session-setup).
- **One user.** Anyone with the token is you. There are no accounts or roles.
- **No sandbox.** Agents run with your permissions. A production relay would run each agent in a container or a separate user account.
- **No client file services.** Because the relay offers no `fs` capability, it can't show a file change or ask about it before the agent writes. It sees only what the agent chooses to report.

Each of these is a good next project.

---

[Back to Part 4](../04-screens/README.md) · [Open the lab](../03-hands-on/lab/README.md) · [Browse the series](../README.md)
