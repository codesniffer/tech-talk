# ACP trip planner lab

[Part 3 walkthrough](../README.md) · [Start](#start) · [First chats](#first-chats) · [Claude Code, Codex and Kiro CLI](#claude-code-codex-and-kiro-cli) · [Connect a phone](#connect-a-phone) · [Tests](#run-the-checks) · [Troubleshooting](#troubleshooting)

Start with a browser and the simulator. No model account or API key is needed. The simulator follows a script: it reads a CSV of saved places, writes a Dhaka weekend plan to `dhaka-plan.docx`, and reads that file back when you ask it to change the plan. Only Claude Code, Codex and Kiro CLI use a live model.

## Start

Download and extract the lab ZIP, or download the repository with **Code → Download ZIP** and open `llms/agent-client-protocol/03-hands-on/lab`. Keep the whole folder together. First launch needs internet access and either [uv](https://docs.astral.sh/uv/getting-started/installation/) or a working Python 3 installation with venv and pip.

| Computer | Launch from the extracted lab folder |
| --- | --- |
| Windows | Double-click **Start.cmd** |
| macOS | Double-click **Start.command**. If blocked, use the terminal command below. |
| Linux | In a terminal in this folder run `sh Start.command` |
| Any platform with uv | Run `uv run --locked bridge.py` |

The launchers use an existing uv or install it locally in `.bootstrap` using Python 3. uv manages Python 3.11–3.14 and the packages listed in [uv.lock](uv.lock). No manual environment activation is needed.

The terminal prints the trip folder's location and a private link, and the browser opens the link. Leave the terminal running. For another tab, copy the **private link from the terminal**, because the browser hides its secret after opening it. Everyone with that link can see all chats, use your agents and answer their questions, so don't share it. Stop the server with Ctrl+C when done.

## The trip folder

Every chat works in one folder, `trip` inside the lab folder. On first start the lab creates it with a copy of [saved-places.csv](data/saved-places.csv). The sidebar lists its files and when each one last changed.

The folder stays when you stop the lab, so the next run picks up where you left off. Delete `trip` to start over. To use another folder, start the lab with `uv run --locked bridge.py --folder PATH`.

## First chats

1. Choose **Plan the weekend**, then **Send**. Expect three days: Old Dhaka on Friday, Shahbag on Saturday and Gulshan on Sunday, then "Saved to dhaka-plan.docx." The file appears under **Trip folder**.
2. Choose **＋ New chat → Simulator → Create chat**. The session ID under the message box changes.
3. Send **What did I ask you before?** The new agent has no earlier messages.
4. Send **Swap day 2 and day 3**. The agent reads `dhaka-plan.docx` from the folder, puts Gulshan on Saturday and saves the file.
5. Switch between chats in the sidebar. On a small screen tap **Chats**.

Each chat has its own agent process and session, and all of them share the trip folder. Chats live in memory while the server runs, and up to eight can be open. Use **Close current chat** to end an idle one. A restart clears every chat but keeps the folder.

The simulator only knows three requests: plan the weekend, swap day 2 and day 3, and what did I ask you before. Anything else gets a short help message.

### Change the evidence

Edit `trip/saved-places.csv` and ask any simulator chat to plan again. Put `Friday` in the last column of Ahsan Manzil to move it to Saturday. Add a second Lalbagh Fort row to see it listed once with a note. Delete the Gulshan rows to get a free day. Keep the header `place,area,closed_on`, and use Friday, Saturday or Sunday for closing days.

## Claude Code, Codex and Kiro CLI

Use one agent, or try them in separate chats. Start in a restricted test environment, such as a spare computer or user account. The trip folder is the agent's working folder, not a sandbox: a live agent runs with your user's access, may run commands, may write outside the folder, sends data to its provider and may incur charges. Use sample data only.

| Agent | Before connecting, in a terminal on the lab computer | Check status |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/quickstart) | Install Claude Code and run `claude auth login` | `claude auth status` |
| [Codex](https://developers.openai.com/codex/cli/) | Install Codex CLI and run `codex login` | `codex login status` |
| [Kiro CLI](https://kiro.dev/docs/cli/) | Install Kiro CLI and run `kiro-cli login` | `kiro-cli whoami` |

Kiro CLI speaks ACP itself, so the relay starts `kiro-cli acp` directly. Claude Code and Codex need a translator. Install [Node.js 22+](https://nodejs.org/) for automatic downloads via npx. The relay (`bridge.py`) prefers an existing `claude-agent-acp` or `codex-acp` executable. Otherwise it requests [Claude Agent ACP 0.118.1](https://www.npmjs.com/package/@agentclientprotocol/claude-agent-acp/v/0.118.1) or [Codex ACP 2.16.1](https://www.npmjs.com/package/@agentclientprotocol/codex-acp/v/2.16.1) via npx on first connection. Restart the lab after changing PATH. The simulator needs none of this.

1. Select **＋ New chat**, then the agent. Read the notice, then select **Connect & verify**.
2. The relay initializes ACP, opens a session in the trip folder, and sends a short prompt asking for `ACP_OK`. The prompt may be billable, and it stays in that agent's chat history.
3. A live chat opens only after the expected text and a normal end of turn. A failure leaves your other chats untouched. The check confirms a working reply at that moment, not an account identity or ongoing availability.
4. Ask the agent to plan or change `dhaka-plan.docx`. Real agents choose their own steps and may save a different layout. Most won't ask before writing, because they already have access. If one does, the question appears in the chat with buttons.

Never enter a password or API key in the page. Sign-in belongs in each agent's own login flow, and no separate API key is needed: each agent reuses the login of its CLI. If the status command says you're signed in but the live check fails, see that agent's setup docs.

## Run the checks

With uv on PATH, run these from the lab folder. If the launcher installed uv locally, use `.bootstrap/bin/uv` on macOS/Linux or `.bootstrap\Scripts\uv.exe` on Windows in place of uv.

```sh
uv run --locked python -m unittest -v
uv run --locked check_api.py
```

The tests exercise the simulator, the saved Word file, reading the plan back from the folder, altered data, per-session memory, a shared folder across chats, message boundaries, the live check, permission answers, cancellation, phone pairing and a race between competing answers. The second command needs permission to bind a temporary loopback port. Neither uses a live agent.

## Connect a phone

[Part 4 of the series](../../04-screens/README.md) walks through this with screenshots. The steps below are the reference.

**Same home Wi-Fi?** Start with the camera and browser on your phone. You don’t need an SSH app for this mode. Your phone must be able to reach the computer, and the browser must accept its HTTPS certificate. If your browser can’t verify it, use the Tailscale or SSH option below.

| Mode | What you need | Same Wi-Fi? |
| --- | --- | --- |
| Local (default) | Two browser tabs on the computer | No network connection after setup |
| Home Wi-Fi | Browser, camera, and a verified local certificate | Yes, or the same trusted LAN |
| Remote | Tailscale on both devices with Serve enabled | No |
| SSH alternative | Phone SSH client and an existing trusted SSH server | Any network that reaches the SSH server |

### Pair on home Wi-Fi

1. Start the lab on the computer. Keep it awake. Use a regular home network, not guest Wi-Fi. Your computer can also use Ethernet on the same router.
2. In the desktop chat, click **Connect phone**. Choose the address of your Wi-Fi or Ethernet adapter, typically 192.168.x.x or 10.x.x.x. Click **Show QR code**. If prompted by a firewall, allow access only on the trusted private network.
3. Scan the QR with your phone camera within two minutes. Open the link in your usual browser. Keep both windows open.
4. **Check HTTPS first.** The temporary certificate is self-signed. Most browsers will warn. The desktop shows its SHA-256 fingerprint under **Address and certificate details**. Only proceed if you can verify the certificate against that fingerprint using a browser or trusted device configuration that supports it. If you cannot, cancel pairing and use Tailscale or SSH. Do not disable certificate checks or install a root certificate from the network.
5. Check that the same six digits appear on both screens. Only then click **Approve phone** on the computer. If the numbers differ, or you didn’t make the request, cancel.
6. On your phone, tap **Chats** and select the same conversation. Click **Plan the weekend** and **Send** on the computer. Look for the plan on both screens, then send **Swap day 2 and day 3** from the phone.
7. On the computer choose **Manage phone → Disconnect phone**. Close the phone tab. The connection also expires automatically after one hour or when the server stops.

The QR is a single-use invitation. Scanning it does not authorize the phone. The private desktop link stays on the computer. One paired tab can read and control **all** chats, including live agents. Treat it like access to your keyboard. Use your own phone and the simulator for the exercise. Disconnecting stops future access but cannot undo an action you already approved.

### Remote access with Tailscale

Use this option for a trusted HTTPS address on a phone that cannot verify the temporary certificate, or when you’re away from home.

1. Sign in to the same private Tailscale network on both devices. Ensure the phone can reach the computer and that your tailnet permits HTTPS and [Tailscale Serve](https://tailscale.com/kb/1312/serve). Restrict access to your own devices.
2. On the computer start the lab. In another terminal run `tailscale serve http://127.0.0.1:8766`. Follow any setup instructions. Keep the command running. Use **Serve**, never public Funnel.
3. On the desktop select **Connect phone → Tailscale · private remote access**. Paste the HTTPS address Serve printed, for example `https://my-pc.example.ts.net`. Choose **Show QR code**. The relay starts a separate loopback listener for the proxy.
4. Scan the QR and compare digits on both devices. Approve on the computer before leaving home. Keep the paired tab, computer and Serve running. When finished disconnect and stop Serve with Ctrl+C.

A new pairing always requires desktop approval. This lab supports short sessions, not unattended remote administration. Never forward ports 8765 or 8766 from your router.

### SSH alternative

For an existing SSH setup, keep phone pairing off. Forward phone port 8765 to the host’s 127.0.0.1 port 8765 using a trusted SSH client. For example:

```sh
ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 user@your-host
```

Verify the SSH host key and open the full private terminal link on your own phone through the tunnel. This gives desktop privileges and bypasses QR pairing. Close the tunnel and stop the lab to invalidate the link.

## Inspect the API

The HTTP API uses a bearer token. The WebSocket receives that token in its first frame. This is one trusted user with several chats, not a multi-user service.

| Route | Purpose |
| --- | --- |
| GET /sessions | The trip folder, its files, and live chats with history and outstanding choices |
| POST /new | Start a chat with mode sim, claude, codex or kiro. Live modes require confirm=true. ask=true makes the simulator ask before saving, for tests. |
| POST /run | Send a prompt with the chat key |
| POST /decide | Supply the chat key, decision key and offered choice ID |
| POST /cancel | Cancel the active turn for a chat key |
| POST /close | End an idle chat |
| WebSocket /events | Receive the same snapshot whenever anything changes |

The lab handles a subset of ACP v1. It keeps the latest 60 event labels per chat and no durable chat history. It does not implement client-side terminal or filesystem services, so agents read and write the trip folder themselves. Closing a chat removes its in-memory history. A provider may retain its own records.

## Troubleshooting

| Symptom | Try this |
| --- | --- |
| QR link won’t load | Check the chosen interface, private firewall and guest network isolation. The address 127.0.0.1 on a phone usually means the phone itself. |
| Phone reports an untrusted certificate | Follow the verification guidance above or use Tailscale Serve. The certificate changes for every invitation. |
| QR expired or already scanned | Cancel pairing and generate a fresh code. Use the same browser tab until approved. |
| Tailscale returns a proxy error | Start Serve and select Tailscale mode in the desktop UI. Port 8766 opens only while pairing or connected. |
| No uv or Python | [Install uv](https://docs.astral.sh/uv/getting-started/installation/), reopen your terminal, and run `uv run --locked bridge.py` inside lab. |
| Launcher blocked or missing execute permission | Inspect the downloaded files. Use the uv command directly or `sh Start.command` on macOS/Linux. |
| Dependency download fails | Check internet access and proxy settings. Update uv if it cannot read the lockfile. |
| Port 8765 in use | Stop the earlier lab with Ctrl+C or reuse its private link. |
| Browser didn’t open or says “Open the private link” | Paste the entire URL printed by the current terminal, including the fragment after #. |
| Sign-in required despite CLI status | Reauthenticate the selected CLI on the same host, check account access and retry. CLI status alone does not prove the adapter can reach a model. |
| Adapter startup fails | Check Node.js 22+, npx, network, supported model and billing. For Kiro CLI, check that `kiro-cli` is on PATH. Review terminal errors without sharing secrets. |
| No permission question appears | Most live agents write without asking. Check **Inspect ACP** for a `session/request_permission` message. |
| The second agent "forgot" the plan | Expected: chats aren't shared. Ask it to read `dhaka-plan.docx` from the folder. |
| Simulator says it can't read the plan | It reads only plans in its own simple format. Ask a simulator chat to plan the weekend first, or delete `trip` to start over. |
| Stuck or disconnected | Check the last tool’s effects before retrying. Restart the lab if necessary. This clears in-memory chats. |
