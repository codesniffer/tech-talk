# ACP chat lab

[Part 3 walkthrough](../README.md) · [Start](#start) · [First chat](#first-chat) · [Codex and Claude](#codex-and-claude) · [Advanced](#advanced) · [Troubleshooting](#troubleshooting)

Start with a browser and the simulator. No model account or API key is needed. The simulator follows a script and calculates totals from two CSVs. Only Codex and Claude Code use a live model.

## Start

Download and extract the lab ZIP, or download the repository with **Code → Download ZIP** and open `llms/agent-client-protocol/03-hands-on/lab`. Keep the whole folder together. First launch needs internet access and either [uv](https://docs.astral.sh/uv/getting-started/installation/) or a working Python 3 installation with venv and pip.

| Computer | Launch from the extracted lab folder |
| --- | --- |
| Windows | Double-click **Start.cmd** |
| macOS | Double-click **Start.command**. If blocked, use the terminal command below. |
| Linux | In a terminal in this folder run `sh Start.command` |
| Any platform with uv | Run `uv run --locked bridge.py` |

The launchers use an existing uv or install it locally in `.bootstrap` using Python 3. uv manages Python 3.11–3.14 and the packages listed in [uv.lock](uv.lock). No manual environment activation is needed.

The browser opens automatically. Leave the terminal running. For another tab, copy the **private link from the terminal**. The browser hides its secret after opening it. Everyone with that link can see all chats, use your agents and approve actions. Do not share it. Stop the server with Ctrl+C when done.

## First chat

1. Choose **Compare the reports**, then **Send**. The first chat is already in Simulator mode.
2. Click **Inspect action**. Check the filenames. Choose **Allow once**.
3. Expect weekly $54,000, register $48,000 and a $6,000 gap. North’s invoice 1042 appears twice.
4. Ask “Why keep West’s invoice?” in the same chat. The simulator explains why both vendors matter. It only handles this exercise, even if you type unrelated questions.
5. Pick **New chat → Simulator → Create chat**. Switch between conversations in the sidebar. On a small screen tap **Chats**.

Chats live in memory while the server runs. Each chat has a separate agent process and a fresh copy of the sample files. Up to eight can be open. Use **Close current chat** to remove an idle conversation from every screen. Keep at least one open. A restart resets all chats.

## Codex and Claude

Choose one provider, or try them in separate chats. Start in a restricted test environment. A temporary working folder does not sandbox an agent. Live agents inherit the host environment and may use tools, send data outside your machine and incur charges. Use synthetic data only.

| Provider | Before connecting, in a terminal on the lab host | Check local status |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/cli/) | Install Codex CLI and run `codex login` | `codex login status` |
| [Claude Code](https://code.claude.com/docs/en/quickstart) | Install Claude Code and run `claude auth login` | `claude auth status` |

Install [Node.js 22+](https://nodejs.org/) for automatic adapter downloads via npx. Restart the lab after changing PATH. The bridge prefers an existing `codex-acp` or `claude-agent-acp` executable. Otherwise it requests [Codex ACP 2.16.1](https://www.npmjs.com/package/@agentclientprotocol/codex-acp/v/2.16.1) or [Claude Agent ACP 0.118.1](https://www.npmjs.com/package/@agentclientprotocol/claude-agent-acp/v/0.118.1) via npx on first connection. The simulator needs neither Node nor a provider login.

1. Select **New chat → Codex** or **Claude Code**. Read the notice, then select **Connect & verify**.
2. The bridge initializes ACP, opens a session, and sends a short model prompt asking for `ACP_OK`. The prompt may be billable. The bridge declines permission requests during this check.
3. A live chat opens only after the expected text and a normal end of turn. Failure leaves your existing chats intact. The test confirms a working reply at that moment, not an account identity or ongoing availability.
4. Try the same sample question. Real agents can choose different steps. If the agent already has read access you may see no approval. Check **Inspect ACP** before diagnosing a stall.

Never enter a password or API key in the dashboard. Authentication belongs in the provider’s own login flow.

## Advanced

### Reproduce the stall

Choose **New chat → Advanced · reproduce a stall → Create chat**. Send a sample prompt and click **Inspect ACP**. The agent asks question 91 while prompt 7 is pending. This exercise deliberately suppresses the approval UI for four seconds and cancels the turn. Compare that log with a fresh simulator chat and the [Part 2 trace](../../02-protocol/trace.jsonl).

### Test two screens

Open the terminal link twice. Choose the same session in both tabs. Start a comparison, reload one tab, and approve on the other. Both should update. Repeat with **Reject**, then with **Stop**. In a separate session, try another prompt while the first is pending.

### Change the evidence

Edit [weekly.csv](data/weekly.csv) and start a **new** simulator chat to copy your changes. Remove the last North row to get a zero gap. Restore that row with 5900 to get a review flag. Restore 6000 when done. Use whole-dollar integers and one [register](data/register.csv) row per vendor and invoice.

### Run checks

With uv on PATH, run these from the lab folder. If the launcher installed uv locally, use `.bootstrap/bin/uv` on macOS/Linux or `.bootstrap\Scripts\uv.exe` on Windows in place of uv.

```sh
uv run --locked python -m unittest -v
uv run --locked check_api.py
```

The tests exercise the simulator, altered data, late approvals, cancellation, session isolation, authentication and a race between competing decisions. The second command needs permission to bind a temporary loopback port. Neither test uses a live provider.

### Try a phone

Use only your own trusted devices. With the host awake and SSH already configured, run `uv run --locked bridge.py --no-browser` on the host. In the phone’s SSH app, forward phone port 8765 to 127.0.0.1 port 8765 on that host. A terminal equivalent is:

```sh
ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 user@your-host
```

Verify the host key. Keep the tunnel open and open the host’s original private link in the phone browser. Close the tunnel and stop the bridge after testing. Do not publish this lab to the internet.

### Inspect the API

The HTTP API uses a bearer token. The WebSocket receives that token in its first frame. This is one trusted user with several chats, not a multi-user service.

| Route | Purpose |
| --- | --- |
| GET /sessions | List live chats, history and outstanding choices |
| POST /new | Start a chat with mode sim, codex or claude. Live modes require confirm=true. |
| POST /run | Send a prompt with the chat key |
| POST /decide | Supply the chat key, decision key and offered choice ID |
| POST /cancel | Cancel the active turn for a chat key |
| POST /close | End an idle chat |
| WebSocket /events | Receive snapshots of all live sessions |

The lab handles a subset of ACP v1. It keeps the latest 60 event labels per chat and no durable history. It does not implement client-side terminal or filesystem services. Closing a chat removes its in-memory history. A provider may retain its own records.

## Troubleshooting

| Symptom | Try this |
| --- | --- |
| No uv or Python | [Install uv](https://docs.astral.sh/uv/getting-started/installation/), reopen your terminal, and run `uv run --locked bridge.py` inside lab. |
| Launcher blocked or missing execute permission | Inspect the downloaded files. Use the uv command directly or `sh Start.command` on macOS/Linux. |
| Dependency download fails | Check internet access and proxy settings. Update uv if it cannot read the lockfile. |
| Port 8765 in use | Stop the earlier lab with Ctrl+C or reuse its private link. |
| Browser didn’t open or says “Open the private link” | Paste the entire URL printed by the current terminal, including the fragment after #. |
| Sign-in required despite CLI status | Reauthenticate the selected CLI on the same host, check account access and retry. CLI status alone does not prove the adapter can reach a model. |
| Adapter startup fails | Check Node.js 22+, npx, network, supported model and billing. Review terminal errors without sharing secrets. |
| Approval never appears | Check **Inspect ACP**. The stall exercise cancels deliberately. Live agents may not ask. |
| Stuck or disconnected | Check the last tool’s effects before retrying. Restart the lab if necessary. This clears in-memory chats. |
