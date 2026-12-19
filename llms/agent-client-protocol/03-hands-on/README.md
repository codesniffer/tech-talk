# Build an ACP Bridge You Can Answer From Your Phone

**Part 3 of 3 · Hands-on lab · Allow 30–45 minutes**

[Part 1 · The reporting puzzle](../01-bridge/README.md) | [Part 2 · Inside ACP](../02-protocol/README.md) | **[Open the lab and setup instructions](lab/README.md)**

Open two browser tabs. In the first, ask an agent to investigate a report. When the agent asks for permission, close that tab.

What should happen to the question?

If you’ve ever closed a window and wondered whether a job was still running, you know why this matters. Today we’ll give the question a home on the server. Then we’ll answer it from a second screen.

In [Part 1](../01-bridge/README.md), our Friday report was $6,000 higher than the invoice register. In [Part 2](../02-protocol/README.md), we found a way for the client and agent to get stuck waiting for each other. This time you can reproduce the stall, inspect the messages, and see the fix work.

All you need for the first run is Python 3.11 or newer and a browser. The simulator runs locally and reads two small CSV files. No AI account is required. If you already use a coding agent, you can try that near the end.

## Meet the two programs

[The lab folder](lab/) contains two Python programs and a web page. The bridge starts the simulator for you.

| Component | Its job |
| --- | --- |
| [Dashboard](lab/index.html) | Sends button clicks to the bridge and shows the latest state |
| [Bridge](lab/bridge.py) | Acts as the ACP client, routes requests and keeps the conversation alive |
| [Simulator](lab/agent.py) | Plays the agent’s role, asks for permission and calculates the discrepancy |

The browser talks to the bridge over HTTP and a WebSocket. The bridge talks to the agent over standard input and output. Closing a browser tab breaks the first connection. The second one can keep going.

We’ll use a simulator because we want the same interruption every time. It follows a fixed script for the conversation and calculates the answer from the files. There’s no language model choosing the next step.

## First, make it fail

Follow the [setup instructions](lab/README.md#1-set-up). From the lab folder, run:

```sh
python bridge.py --stall
```

Open the private link printed in your terminal. Click **Compare files** and watch the message list.

The bridge sends prompt 7. The agent announces a tool call and asks question 91. You can see the request arrive, yet there’s no approval button.

After four seconds the bridge cancels the turn. We deliberately suppressed the permission handler for this exercise. The timer means you can observe the failure without having to kill a frozen process.

Before continuing, try to explain why a longer timeout wouldn’t solve the problem. What piece of information does the agent still need?

## Let the agent ask a question

Stop the bridge with Ctrl+C. Run the same program without the stall switch.

```sh
python bridge.py
```

Open the new link in two tabs. Click **Compare files** in one. Leave the question unanswered for a moment.

![The desktop dashboard shows permission request 91 alongside the live ACP message list.](images/dashboard.png)

Look at the two sides of the screen. The left shows a decision about two files. The right shows how the question got there.

1. The bridge and the agent agree on a protocol version.
2. The agent creates a conversation for the sample folder.
3. The bridge asks for the comparison in request 7.
4. The agent sends a progress update and asks for permission in request 91.

Find the same sequence in the [Part 2 trace](../02-protocol/trace.jsonl). The wording differs slightly. The order of the requests is what matters.

### Why does the button work this time?

Open [bridge.py](lab/bridge.py) and find `dispatch`. When a permission request arrives, the bridge creates a one-time key and stores the available choices. It can return to reading messages immediately.

The dashboard receives the updated state. When you choose an option, the browser sends the decision key and the selected option back to the bridge. Only then does the bridge write the response to the agent.

There are two clocks here. The program can process a message in milliseconds. You might take five minutes to decide. The program needs to keep listening during those five minutes.

## Walk away from the first screen

Close the first tab. Refresh the second one. The question should still be there.

Choose **Inspect action**. Check that the simulator wants to read the two sample files. Now choose **Allow once**.

<img src="images/mobile.png" width="360" alt="A phone-sized browser shows a $6,000 gap and North invoice 1042 appearing twice.">

*The same dashboard in a phone-sized browser. A physical phone is optional.*

You should see the result before the final response to prompt 7. The dashboard can receive several messages quickly enough to paint them together. Use the event list to check their order.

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

Restart the bridge after each edit. It works on temporary copies made at startup.

Why flag the $5,900 row? It could be a correction. The program can show us a disagreement. Deciding which bill is valid belongs to the person responsible for the register.

## Make two screens disagree

Open the same private link twice. Start another comparison. Approve on one screen and watch the other screen lose its buttons. Try **Stop** on the next run while a question is pending.

It’s surprisingly hard to press two buttons at precisely the same time. Let a test do it.

```sh
python -m unittest -v
python check_api.py
```

The second command sends conflicting decisions concurrently. One gets HTTP 200. The other gets 409, which means the decision is no longer available. The agent receives one answer.

Look at `decide` in the bridge. It validates the option and removes the pending request before sending the reply. There’s no pause between checking and removing it. That works within one Python event loop. With multiple server processes you would need a shared record and a conditional update like the one in Part 2.

The test also checks that an old key cannot answer a new question. Two identical buttons can represent different decisions.

## Take it to a phone

If your computer already accepts trusted SSH connections, try the [phone exercise](lab/README.md#6-try-your-phone-optional). A private tunnel lets the phone reach the bridge while the service stays bound to the computer’s loopback address. Use the simulator, keep the host awake, and keep the private link to yourself.

When you answer the question on your phone, the files stay on the computer. The simulator does the arithmetic there. Your phone sends a choice and receives an updated view.

## Swap in a coding agent

With the simulator working, try a tool you already have installed and signed in. The [live-agent instructions](lab/README.md#5-connect-a-real-agent-optional) cover Kiro CLI, Codex and Claude Code. Use a restricted environment with synthetic files. Real agents may access other resources and contact a paid model provider.

For example, with an authenticated Kiro CLI that supports ACP, stop the first bridge and run:

```sh
python bridge.py --agent kiro
```

The browser still asks for a comparison. The bridge now starts Kiro CLI instead of the simulator. Watch what changes. Does it ask before reading? Does it use one tool call or several? Does it distinguish North from West?

The real agent can choose different steps and request different permissions. It may already be allowed to read the samples. A missing approval button alone doesn’t prove the client is stuck. Check whether the agent actually sent a permission request.

## What you built

You started with a report that didn’t add up. You ended with a working client that can keep a conversation alive when a screen disappears, handle a question in the middle of a turn, and reject a late answer.

Here’s one last experiment. Start a comparison, wait for the approval, close **both** tabs, and reopen the original private link while the bridge is still running.

If the question is waiting for you, you know exactly where it lived.

---

[Open the lab](lab/README.md) · [Review the protocol](../02-protocol/README.md) · [Browse the series](../README.md)
