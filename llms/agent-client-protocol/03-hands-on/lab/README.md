# Friday report · ACP bridge lab

[Read Part 3](../README.md) · [Part 2 trace](../../02-protocol/trace.jsonl) · [Series](../../README.md)

Run a Python bridge, a web dashboard and a separate ACP simulator. Start with the simulator, which needs no model account. The optional live path runs a locally installed coding agent.

## 1. Set up

Use Python 3.11 or newer and a modern browser. Download the repository from GitHub with **Code → Download ZIP** and extract it, or clone it. In the repository root run:

```sh
cd llms/agent-client-protocol/03-hands-on/lab
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell users can stay in the lab directory and use the environment directly:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe bridge.py
```

Replace 3.12 with your installed version. Use that same Python executable for the commands below. If you extracted a standalone copy of the lab, start inside the folder containing bridge.py.

## 2. Find the stall

```sh
python bridge.py --stall
```

Open the private URL printed in your terminal. Choose **Compare files**. The simulator asks for permission. For four seconds the bridge deliberately withholds the decision UI, then cancels the turn. This bounded demonstration reproduces the symptom of a blocked reader. It does not freeze the event loop.

Stop the server with Ctrl+C. The link changes on each start.

## 3. Run the working bridge

```sh
python bridge.py
```

Open the new terminal link in two tabs. Use the original link for each tab because the dashboard removes its secret fragment from the address bar. Keep the link private. It grants control over this session.

1. In tab A click **Compare files**. Look for prompt 7, a tool update and permission 91.
2. Reload tab A. Its pending decision should still appear. Open **Inspect action** in tab B and choose **Allow once**.
3. Both tabs should show weekly $54,000, register $48,000, gap $6,000 and North invoice 1042. Only one tool card should appear.
4. Run again and choose **Reject**. The simulator declines to open the files.
5. Start once more and click **Stop** while the decision is waiting. Both tabs should lose their buttons and show `cancelled`.

The server copies [register.csv](data/register.csv) and [weekly.csv](data/weekly.csv) into a new temporary working directory on startup. To try a change, stop the server, remove the final North row from weekly.csv, then restart. Expect a zero gap. Restore the row and change its amount to 5900. Expect a review flag. Restore 6000 when done. Use whole-dollar integers and a single register row per vendor and invoice.

## 4. Check your work

Run these commands from the lab directory. They start their own simulator processes.

```sh
python -m unittest -v
python check_api.py
```

The first command covers the bounded stall, duplicate replies, invalid options, cancellation, rejection, stale approvals and changes to the input data. The second starts a temporary loopback HTTP server. Two simultaneous decisions must yield a 200 and a 409. An unauthenticated session read must yield a 401.

## 5. Connect a real agent (optional)

Use a disposable, restricted development environment. The temporary working directory is **not a sandbox**. The agent inherits your environment and can have more access than the sample files. A provider may receive data and charge for usage. Keep real records and unrelated credentials out of this environment. Never approve an action you cannot assess.

Install one ACP-capable tool from its publisher. Sign in through its normal CLI first. Stop the simulator and choose one command.

| Required command on PATH | Start the bridge |
| --- | --- |
| [Kiro CLI](https://kiro.dev/docs/cli/) with ACP support | `python bridge.py --agent kiro` |
| [codex-acp](https://github.com/zed-industries/codex-acp) | `python bridge.py --agent codex` |
| [claude-agent-acp](https://github.com/zed-industries/claude-agent-acp) | `python bridge.py --agent claude` |

The bridge starts the selected executable over stdio. It expects ACP v1, existing authentication, an agent with its own file tools, and no required client-side terminal or filesystem services. The fixed prompt is in [bridge.py](bridge.py). Real agents choose their own actions, IDs and approval options. A read may require no approval. Compare the answer with the CSVs, not the wording in the screenshot.

If startup fails, check the executable name and login from the same shell. An authentication request that requires interactive ACP sign-in is outside this sample. For a missing method, check the agent's required client capabilities. If the process dies, restart the bridge. If a live action was interrupted, inspect its effects first.

## 6. Try your phone (optional)

Two tabs are enough for the lab. For a phone, use the simulator and an existing trusted SSH connection to the machine running the bridge. In a phone SSH client with local forwarding, forward phone port 8765 to 127.0.0.1 port 8765 on that machine. The equivalent command in a phone terminal is:

```sh
ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 user@your-host
```

Verify the host key, keep the tunnel open, and open the bridge’s private terminal link in the phone browser. Keep the host awake. Close the tunnel and stop the bridge when finished. Do not expose the lab port to the internet.

## Interface and limits

This is a single-user teaching app. The REST endpoints require an Authorization header with the bearer token from the URL fragment. The dashboard sends the same token as the first WebSocket frame. The server accepts loopback hostnames on port 8765.

| Route | Purpose |
| --- | --- |
| GET /session | Current view, including pending decisions |
| POST /run | Start one fixed comparison, conflict if busy |
| POST /decide | Supply JSON with the current decision key and an offered choice ID |
| POST /cancel | Ask the agent to cancel the current turn |
| WebSocket /events | Receive a full snapshot on connection and subsequent changes |

The app keeps the latest turn, pending options and 60 event labels in memory. It has no persistent history, per-user access control, automatic retries or restart recovery. Every holder of the private link has the same privileges. Restarting invalidates the old link. The application only handles the subset of ACP used here.
