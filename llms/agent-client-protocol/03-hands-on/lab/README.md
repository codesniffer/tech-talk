# ACP chat lab

[Part 3 walkthrough](../README.md) · [Start](#start) · [First chat](#first-chat) · [Codex and Claude](#codex-and-claude) · [Connect a phone](#connect-a-phone) · [Advanced](#advanced) · [Troubleshooting](#troubleshooting)

Start with a browser and the simulator. No model account or API key is needed. The simulator follows a script and builds a Dhaka weekend plan from one CSV of saved places. Only Codex and Claude Code use a live model.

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

1. Choose **Plan the weekend**, then **Send**. The first chat is already in Simulator mode.
2. Click **Inspect action**. Check the file name, `dhaka-plan.docx`. Choose **Allow once**.
3. Expect three days: Old Dhaka on Friday, Shahbag on Saturday and Gulshan on Sunday, then "Saved to dhaka-plan.docx."
4. Choose **Swap day 2 and day 3** and send it in the same chat. Gulshan moves to Saturday. The simulator only handles this exercise, even if you type unrelated questions.
5. Pick **New chat → Simulator → Create chat**. Switch between conversations in the sidebar. On a small screen tap **Chats**.

Chats live in memory while the server runs. Each chat has a separate agent process and a fresh copy of the saved places. The plan file is written into that chat's temporary folder. Up to eight can be open. Use **Close current chat** to remove an idle conversation from every screen. Keep at least one open. A restart resets all chats.

## Codex and Claude

Choose one provider, or try them in separate chats. Start in a restricted test environment. A temporary working folder does not sandbox an agent. Live agents inherit the host environment and may use tools, send data outside your machine and incur charges. Use synthetic data only.

| Provider | Before connecting, in a terminal on the lab host | Check local status |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/cli/) | Install Codex CLI and run `codex login` | `codex login status` |
| [Claude Code](https://code.claude.com/docs/en/quickstart) | Install Claude Code and run `claude auth login` | `claude auth status` |

Install [Node.js 22+](https://nodejs.org/) for automatic adapter downloads via npx. Restart the lab after changing PATH. The relay (`bridge.py`) prefers an existing `codex-acp` or `claude-agent-acp` executable. Otherwise it requests [Codex ACP 2.16.1](https://www.npmjs.com/package/@agentclientprotocol/codex-acp/v/2.16.1) or [Claude Agent ACP 0.118.1](https://www.npmjs.com/package/@agentclientprotocol/claude-agent-acp/v/0.118.1) via npx on first connection. The simulator needs neither Node nor a provider login.

1. Select **New chat → Codex** or **Claude Code**. Read the notice, then select **Connect & verify**.
2. The relay initializes ACP, opens a session, and sends a short model prompt asking for `ACP_OK`. The prompt may be billable. The relay declines permission requests during this check.
3. A live chat opens only after the expected text and a normal end of turn. Failure leaves your existing chats intact. The test confirms a working reply at that moment, not an account identity or ongoing availability.
4. Try the same sample request. Real agents can choose different steps and may save a different file format. If the agent already has write access you may see no approval. Check **Inspect ACP** before diagnosing a stall.

Never enter a password or API key in the dashboard. Authentication belongs in the provider’s own login flow.

**No separate API key is needed.** Each adapter reuses the login of its CLI. One exception: if your `claude` command reaches the model through Amazon Bedrock (or another cloud provider) instead of a Claude account, the adapter can't tell. It reports "not logged in" even though `claude` works. Start the lab with the same provider settings that `claude` uses, for example:

```bash
CLAUDE_CODE_USE_BEDROCK=1 AWS_REGION=us-west-2 python bridge.py
```

`claude auth status` shows which method your CLI uses. Use the region your setup expects.

## Advanced

### Reproduce the stall

Choose **New chat → Advanced · reproduce a stall → Create chat**. Send the sample request and click **Inspect ACP**. The agent asks question 91 while request 7 is still open. This exercise deliberately suppresses the approval UI for four seconds and cancels the turn. Compare that log with a fresh simulator chat and the [Part 2 trace](../../02-protocol/trace.jsonl).

### Test two screens

Open the terminal link twice. Choose the same session in both tabs. Start a plan, reload one tab, and approve on the other. Both should update. Repeat with **Reject**, then with **Stop**. In a separate session, try another prompt while the first is pending.

### Change the evidence

Edit [saved-places.csv](data/saved-places.csv) and start a **new** simulator chat to copy your changes. Put `Friday` in the last column of Ahsan Manzil to move it to Saturday. Add a second Lalbagh Fort row to see it listed once with a note. Delete the Gulshan rows to get a free day. Keep the header `place,area,closed_on`, and use Friday, Saturday or Sunday for closing days. Restore the file when done.

### Run checks

With uv on PATH, run these from the lab folder. If the launcher installed uv locally, use `.bootstrap/bin/uv` on macOS/Linux or `.bootstrap\Scripts\uv.exe` on Windows in place of uv.

```sh
uv run --locked python -m unittest -v
uv run --locked check_api.py
```

The tests exercise the simulator, the saved Word file, altered data, late approvals, cancellation, session isolation, authentication and a race between competing decisions. The second command needs permission to bind a temporary loopback port. Neither test uses a live provider.

## Connect a phone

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
6. On your phone, tap **Chats** and select the same conversation. Click **Plan the weekend** and **Send** on the computer. Choose **Allow once** on the phone. Look for the three-day plan on both screens.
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
| Adapter startup fails | Check Node.js 22+, npx, network, supported model and billing. Review terminal errors without sharing secrets. |
| Approval never appears | Check **Inspect ACP**. The stall exercise cancels deliberately. Live agents may not ask. |
| Stuck or disconnected | Check the last tool’s effects before retrying. Restart the lab if necessary. This clears in-memory chats. |
