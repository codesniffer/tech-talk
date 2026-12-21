# Build an ACP Relay You Can Answer From Your Phone

**Part 3 of 4 · Hands-on lab · Allow 30–45 minutes**

[Part 1 · Switch the agent](../01-bridge/README.md) | [Part 2 · What happens when you switch](../02-protocol/README.md) | **[Start the lab](lab/README.md#start)** · [Live agents](lab/README.md#codex-and-claude) · [Troubleshooting](lab/README.md#troubleshooting)

Open two browser tabs. In the first, ask an agent to plan Maya's weekend in Dhaka. When the agent asks for permission to save the plan, close that tab.

What should happen to the question?

In [Part 1](../01-bridge/README.md), Maya's phone stayed silent at 08:50. In [Part 2](../02-protocol/README.md), we followed the messages and found why: the relay waited for "finished" while the agent waited for her answer. Today you run a small relay yourself. You'll reproduce the silent phone, watch the fix work, and answer the question from a second screen.

The launchers use uv to set up Python and the lab dependencies. You'll need a browser, internet access on first launch, and either uv or Python 3. The simulator runs locally and reads one small CSV file of saved places. No AI account is required. If you already use a coding agent, you can try that near the end.

## Meet the three pieces

[The lab folder](lab/) contains two Python programs and a web page. The relay starts the simulator for you.

| Component | Its job |
| --- | --- |
| [Dashboard](lab/index.html) | Sends button clicks to the relay and shows the latest state |
| [Relay](lab/bridge.py) | Acts as the ACP client, routes requests and keeps the conversation alive. The file is called `bridge.py`. |
| [Simulator](lab/agent.py) | Plays the agent's role, asks before saving, and writes the plan to `dhaka-plan.docx` |

The browser talks to the relay over HTTP and a WebSocket. The relay talks to the agent over standard input and output. Closing a browser tab breaks the first connection. The second one keeps going.

We use a simulator because we want the same interruption every time. It follows a fixed script and builds the plan from the CSV file. There's no language model choosing the next step.

## Beginner · Your first chat

Download the repository and open the [lab folder](lab/README.md#start). On Windows double-click **Start.cmd**. On macOS double-click **Start.command**. On Linux run `sh Start.command`. With uv installed you can also use one command on all three platforms.

```sh
uv run --locked bridge.py
```

The browser opens a chat workspace. The sidebar lists your conversations. Each one has an agent, a message history and its own copy of the saved places. We'll start with the simulator. You can add a live Codex or Claude Code chat later.

Open the private terminal link in a second tab. In the first tab choose **Plan the weekend** and press **Send**. Leave the question unanswered for a moment.

<p align="center"><img src="images/dashboard.png" width="640" alt="The desktop dashboard shows the request to save dhaka-plan.docx in the Dhaka weekend chat."></p>

Select **Inspect ACP**. The log shows how a question about one file reached your screen.

1. The relay and the agent agree on a protocol version.
2. The agent opens a conversation for the sample folder.
3. The relay sends the request to plan the weekend as request 7.
4. The agent sends a progress update and asks for permission in request 91.

Find the same sequence in the [Part 2 trace](../02-protocol/trace.jsonl). The wording differs slightly. The order of the requests is what matters.

### What keeps the question alive?

Open [bridge.py](lab/bridge.py) and find `dispatch`. When a permission request arrives, the relay creates a one-time key and stores the available choices. Then it goes straight back to reading messages.

The dashboard receives the updated state. When you choose an option, the browser sends the decision key and the chosen option back to the relay. Only then does the relay write the reply to the agent.

There are two clocks here. The program handles a message in milliseconds. Maya might take five minutes to decide. The program has to keep listening during those five minutes.

### Why one message per line?

Look at `read` in the same file. The agent writes one JSON message per line, and the relay reads one line at a time. A single read from the pipe can hold half a message or several, so a relay must collect bytes until it sees a newline. Diagnostics belong on standard error. If an agent printed "Ready!" to standard output, the relay would try to read it as JSON and fail.

## Walk away from the first screen

Close the first tab. Refresh the second one and select the same conversation in **Chats**. The question should still be there.

Choose **Inspect action**. Check that the simulator wants to save `dhaka-plan.docx`. Now choose **Allow once**.

<img src="images/mobile.png" width="360" alt="A phone-sized browser shows the three-day Dhaka plan, saved to dhaka-plan.docx.">

*The same dashboard in a phone-sized browser. A physical phone is optional.*

You should see the plan before the final reply to request 7. The dashboard can receive several messages quickly enough to paint them together. Open **Inspect ACP** to check their order. Now choose **Swap day 2 and day 3** and send it in the same chat. The simulator handles a few requests about this example. It always rebuilds the plan from the file, even if you ask about something else.

The app uses a simple recovery strategy. Each time a screen connects, the relay sends a complete snapshot of the current turn. A new tab can redraw a waiting question without asking the agent to repeat it. Stop the Python process, though, and the in-memory session is gone.

## Can you trust the answer?

Open [saved-places.csv](lab/data/saved-places.csv). It lists eight invented places in three areas: Old Dhaka, Shahbag and Gulshan. The last column says which day a place is closed. All of them are open every day.

The file gives us a way to test the simulator. If it just printed a fixed plan, it would look perfect on the first run. Try changing the evidence.

| Change to saved-places.csv | Expected result |
| --- | --- |
| Type `Friday` in the last column of Ahsan Manzil | Ahsan Manzil moves to Saturday, with a note saying why |
| Add `Lalbagh Fort,Old Dhaka,` as a new last line | The plan lists it once and notes the repeat |
| Delete the two Gulshan rows | Day 3 becomes a free day |

Choose **New chat → Simulator** after each edit. Only new sessions pick up the changed file. Switch back to the original conversation to compare plans. Restore the original file when you finish.

The sample data is invented. Before a real trip, check opening days with the place itself. A planner can only be as right as the list it reads, and that is true of a real agent too.

## Advanced · Reproduce the silent phone

Choose **New chat → Advanced · reproduce a stall**. Send the sample request and open **Inspect ACP**. The agent asks for permission, but this time the relay deliberately ignores the question. After four seconds it cancels the turn.

Request 7 needs the plan. The plan needs your answer to request 91. A longer timeout wouldn't supply that answer. In the working chat, the dispatcher handles question 91 while request 7 is still open. Switch between the two sessions and compare their logs.

## Make two screens answer at once

Open the same private link twice and select the same regular simulator session. Start another plan. Approve on one screen and watch the other screen lose its buttons. Try **Stop** on the next run while a question is waiting.

It's surprisingly hard to press two buttons at exactly the same time. Let a test do it.

```sh
uv run --locked python -m unittest -v
uv run --locked check_api.py
```

The second command sends two different answers to the same question at once. One gets HTTP 200. The other gets 409, which means the question has already been answered. The agent receives one answer.

Look at `decide` in the relay. It checks the option and removes the waiting question before it sends the reply. Nothing runs between checking and removing. That works within one Python event loop. With several server processes you would need a shared record and a conditional update like the one in Part 2.

The test also checks that an old key can't answer a new question. Two identical buttons can belong to different questions.

## Take it to a phone

Maya is leaving her desk. The plan is still being made on the computer. Can she answer the next question from the taxi?

On your home network, open **Connect phone** on the computer, choose the Wi-Fi address and select **Show QR code**. Scan the code with your phone camera. Once the secure connection is verified, compare the six digits on both screens. Click **Approve phone** on the computer.

Open **Chats** on the phone and select the Dhaka weekend. Start the plan on the computer and answer the question on your phone. Both screens should show the same result.

The computer still runs the relay and holds the files. The phone uses its browser. No SSH app is needed for this Wi-Fi mode. The computer must stay awake and reachable.

**A note about HTTPS.** Home computers rarely have a certificate your phone trusts. This lab generates a temporary one. If the browser can't verify it, use the [private Tailscale option](lab/README.md#remote-access-with-tailscale) or an existing SSH tunnel. The [phone guide](lab/README.md#connect-a-phone) covers each step. Two tabs on one computer also work for the entire exercise.

Choose **Manage phone → Disconnect phone** when you finish. The invitation lasts two minutes and a paired tab can control all your chats for up to an hour.

## Try Codex and Claude Code side by side

Follow the [live-agent setup](lab/README.md#codex-and-claude) in a restricted environment. Choose **New chat → Codex** or **Claude Code**. Select **Connect & verify** to launch the adapter and send a small test prompt. Provider usage may incur charges.

Here's a failure worth looking for. An agent can initialize, open a session and still fail when it contacts the model. That's why the lab waits for an actual reply before it opens a live chat. If the check fails, you can keep working in the simulator. Open **Setup help** for the sign-in commands.

If you have both accounts, open a separate conversation for each. This is the dropdown from Part 1. Give both agents the same instruction.

> Plan a weekend in Dhaka from saved-places.csv, one area per day. Save it as dhaka-plan.docx. Tell me which rows you used.

Switch between the sessions while the agents work. Does each one ask before it saves? Does each produce a real Word file, or something else with that name? Open the files and compare. Then ask a follow-up in one chat and confirm that the other conversation knows nothing about it.

### What we saw with real agents

We sent that exact prompt to both agents through this lab. Your run will differ, because agents choose their own steps.

**Codex** read the CSV, wrote a small script and produced a real `.docx` file. It planned two days: Old Dhaka on Saturday (rows 2–5) and Shahbag on Sunday (rows 6–7). It left out Gulshan (rows 8–9) and said so.

<p align="center"><img src="images/live-codex.png" width="640" alt="Codex answers in the lab chat. It lists the rows it used and says rows 8 to 9 were left out. Below the answer is a list of the shell commands it ran."></p>

No approval card appeared. Open **Inspect ACP** and you can see why: the log holds only `session/update` messages (tool calls, thoughts and text) and the final response. There is no `session/request_permission`. Codex already had write access to its folder, so it never asked.

<p align="center"><img src="images/live-codex-acp.png" width="640" alt="The ACP message log for the Codex chat. Every line is a session/update from the agent. None is a permission request."></p>

**Claude Code** also wrote a real `.docx` and also chose two days and dropped Gulshan. It explained the choice and pointed out that the `closed_on` column is empty, so it couldn't plan around closing days. It never asked for approval either. Its tool list shows something worth noticing: it ran `pip3 install python-docx` on the host to get a library it wanted. Nothing in ACP required it to ask first.

<p align="center"><img src="images/live-claude.png" width="640" alt="Claude Code answers in the lab chat. It shows a table of rows 2 to 7 with the day each one goes on, and says rows 8 to 9 are unused."></p>

Three lessons from these runs:

- **A missing approval card is not a bug in the relay.** The agent decides when to send `session/request_permission`. Inspect the log before you assume a stall.
- **Read the file, not just the reply.** Both agents said "weekend" meant two days, although the simulator plans three. Both answers were reasonable, and both were different from what you might expect.
- **"No approval" can mean more than a saved file.** An agent with shell access can install software or change files outside its folder. That's why the setup guide asks for a restricted environment.

## What you built

You started with a phone that never buzzed. You ended with a working relay that keeps a conversation alive when a screen disappears, handles a question in the middle of a turn, and ignores a late answer.

Here's one last experiment. Start a plan, wait for the question, close **both** tabs, and reopen the original private link while the relay is still running.

If the question is waiting for you, you know exactly where it lived.

---

Want to know how the relay works inside? [Part 4](../04-design/README.md) walks through its design, piece by piece.

[Open the lab](lab/README.md) · [Part 4 · How the lab is built](../04-design/README.md) · [Browse the series](../README.md)
