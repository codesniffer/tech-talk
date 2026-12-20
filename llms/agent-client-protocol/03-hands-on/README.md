# Build an ACP Bridge You Can Answer From Your Phone

**Part 3 of 3 · Hands-on lab · Allow 30–45 minutes**

[Part 1 · One trip, three screens](../01-bridge/README.md) | [Part 2 · Inside ACP](../02-protocol/README.md) | **[Start the lab](lab/README.md#start)** · [Live agents](lab/README.md#codex-and-claude) · [Troubleshooting](lab/README.md#troubleshooting)

Open two browser tabs. In the first, ask an agent to investigate a report. When the agent asks for permission, close that tab.

What should happen to the question?

If you’ve ever closed a window and wondered whether a job was still running, you know why this matters. Today we’ll give the question a home on the server. Then we’ll answer it from a second screen.

In [Part 1](../01-bridge/README.md), our Friday report was $6,000 higher than the invoice register. In [Part 2](../02-protocol/README.md), we found a way for the client and agent to get stuck waiting for each other. This time you can reproduce the stall, inspect the messages, and see the fix work.

The launchers use uv to set up Python and the lab dependencies. You’ll need a browser, internet access on first launch, and either uv or Python 3. The simulator runs locally and reads two small CSV files. No AI account is required. If you already use a coding agent, you can try that near the end.

## Meet the two programs

[The lab folder](lab/) contains two Python programs and a web page. The bridge starts the simulator for you.

| Component | Its job |
| --- | --- |
| [Dashboard](lab/index.html) | Sends button clicks to the bridge and shows the latest state |
| [Bridge](lab/bridge.py) | Acts as the ACP client, routes requests and keeps the conversation alive |
| [Simulator](lab/agent.py) | Plays the agent’s role, asks for permission and calculates the discrepancy |

The browser talks to the bridge over HTTP and a WebSocket. The bridge talks to the agent over standard input and output. Closing a browser tab breaks the first connection. The second one can keep going.

We’ll use a simulator because we want the same interruption every time. It follows a fixed script for the conversation and calculates the answer from the files. There’s no language model choosing the next step.

## Beginner · Your first chat

Download the repository and open the [lab folder](lab/README.md#start). On Windows double-click **Start.cmd**. On macOS double-click **Start.command**. On Linux run `sh Start.command`. With uv installed you can also use one command on all three platforms.

```sh
uv run --locked bridge.py
```

The browser opens a chat workspace. The sidebar lists your conversations. Each one has an agent, a message history and its own copies of the reports. We’ll start with the simulator. You can add a live Codex or Claude Code chat later.

Open the private terminal link in a second tab. In the first tab choose **Compare the reports** and press **Send**. Leave the question unanswered for a moment.

![The desktop dashboard shows permission request 91 in the Friday report chat.](images/dashboard.png)

Select **Inspect ACP**. The log shows how a decision about two files reached your screen.

1. The bridge and the agent agree on a protocol version.
2. The agent creates a conversation for the sample folder.
3. The bridge asks for the comparison in request 7.
4. The agent sends a progress update and asks for permission in request 91.

Find the same sequence in the [Part 2 trace](../02-protocol/trace.jsonl). The wording differs slightly. The order of the requests is what matters.

### What keeps the question alive?

Open [bridge.py](lab/bridge.py) and find `dispatch`. When a permission request arrives, the bridge creates a one-time key and stores the available choices. It can return to reading messages immediately.

The dashboard receives the updated state. When you choose an option, the browser sends the decision key and the selected option back to the bridge. Only then does the bridge write the response to the agent.

There are two clocks here. The program can process a message in milliseconds. You might take five minutes to decide. The program needs to keep listening during those five minutes.

## Walk away from the first screen

Close the first tab. Refresh the second one and select the same conversation in **Chats**. The question should still be there.

Choose **Inspect action**. Check that the simulator wants to read the two sample files. Now choose **Allow once**.

<img src="images/mobile.png" width="360" alt="A phone-sized browser shows a $6,000 gap and North invoice 1042 appearing twice.">

*The same dashboard in a phone-sized browser. A physical phone is optional.*

You should see the result before the final response to prompt 7. The dashboard can receive several messages quickly enough to paint them together. Open **Inspect ACP** to check their order. Now type “Why keep West’s invoice?” in the same chat. The simulator handles a few questions about this example. It always compares the files, even if you ask about another topic.

The app uses a simple recovery strategy. Each time a screen connects, the bridge sends a complete snapshot of the current turn. A new tab can redraw a pending question without asking the agent to repeat it. Stop the Python process, though, and the in-memory session is gone.

## Can you trust the answer?

Open [register.csv](lab/data/register.csv) and [weekly.csv](lab/data/weekly.csv). South contributes $36,000. North and West each contribute $6,000. The weekly file includes North a second time.

The two files give us a useful way to test the implementation. If the simulator merely printed the answer from Part 1, it would look perfect on the first run.

Try changing the evidence.

| Change to the weekly file | Expected result |
| --- | --- |
| Remove the final North row | Both totals become $48,000 |
| Restore that row with $5,900 | The gap becomes $5,900 and North needs review |
| Restore the original $6,000 | The simulator identifies the repeated invoice again |

Choose **New chat → Simulator** after each edit. Only new sessions pick up the changed files. Switch back to the original conversation to compare results.

Why flag the $5,900 row? It could be a correction. The program can show us a disagreement. Deciding which bill is valid belongs to the person responsible for the register.

## Advanced · Reproduce the stalled client

Choose **New chat → Advanced · reproduce a stall**. Send the sample question and open **Inspect ACP**. The agent asks for permission, but this time we deliberately suppress the approval. After four seconds the bridge cancels the turn.

Request 7 needs the comparison. The comparison needs your answer to request 91. A longer timeout won’t supply that answer. In the working chat, the dispatcher handles question 91 while prompt 7 is still open. Compare the logs by switching between the two sessions.

## Make two screens disagree

Open the same private link twice and select the same regular simulator session. Start another comparison. Approve on one screen and watch the other screen lose its buttons. Try **Stop** on the next run while a question is pending.

It’s surprisingly hard to press two buttons at precisely the same time. Let a test do it.

```sh
uv run --locked python -m unittest -v
uv run --locked check_api.py
```

The second command sends conflicting decisions concurrently. One gets HTTP 200. The other gets 409, which means the decision is no longer available. The agent receives one answer.

Look at `decide` in the bridge. It validates the option and removes the pending request before sending the reply. There’s no pause between checking and removing it. That works within one Python event loop. With multiple server processes you would need a shared record and a conditional update like the one in Part 2.

The test also checks that an old key cannot answer a new question. Two identical buttons can represent different decisions.

## Take it to a phone

You’re leaving your desk. The comparison is still running on the computer. Can you answer the next question from the kitchen?

On your home network, open **Connect phone** on the computer, choose the Wi-Fi address and select **Show QR code**. Scan the code with your phone camera. Once the secure connection is verified, compare the six digits on both screens. Click **Approve phone** on the computer.

Open **Chats** on the phone and select the Friday report. Start the check on the computer and answer it on your phone. Both screens should show the same result.

The computer still runs the bridge and reads the files. The phone uses its browser. There’s no SSH app required for this Wi-Fi mode. The computer must stay awake and reachable.

**A note about HTTPS.** Home computers rarely have a certificate your phone trusts. This lab generates a temporary one. If the browser cannot verify it, use the [private Tailscale option](lab/README.md#remote-access-with-tailscale) or an existing SSH tunnel. The [phone guide](lab/README.md#connect-a-phone) covers each step. Two tabs on one computer also work for the entire exercise.

Choose **Manage phone → Disconnect phone** when you finish. The invitation lasts two minutes and a paired tab can control all your chats for up to an hour.

## Try Codex and Claude Code side by side

Follow the [live-agent setup](lab/README.md#codex-and-claude) in a restricted environment. Choose **New chat → Codex** or **Claude Code**. Select **Connect & verify** to launch the adapter and send a small test prompt. Provider usage may incur charges.

Here’s a failure worth looking for. An agent can initialize, create a session and still fail when it contacts the model. That’s why the lab waits for an actual reply before it opens a live chat. If the check fails, you can keep working in the simulator. Open **Setup help** for the sign-in commands.

If you have both accounts, open a separate conversation for each. Give both agents the same instruction.

> Compare the two CSV files. Why is the report off by $6,000? Show the rows you relied on. Leave the files unchanged.

Switch between the sessions while the agents work. Does each ask for permission? Which one explains why West’s invoice is valid? Check the evidence, then ask a follow-up in one chat and confirm that the other conversation stays separate.

## What you built

You started with a report that didn’t add up. You ended with a working client that can keep a conversation alive when a screen disappears, handle a question in the middle of a turn, and reject a late answer.

Here’s one last experiment. Start a comparison, wait for the approval, close **both** tabs, and reopen the original private link while the bridge is still running.

If the question is waiting for you, you know exactly where it lived.

---

[Open the lab](lab/README.md) · [Review the protocol](../02-protocol/README.md) · [Browse the series](../README.md)
