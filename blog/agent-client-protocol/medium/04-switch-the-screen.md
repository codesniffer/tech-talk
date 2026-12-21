# Switch the Screen: Start on Your Laptop, Carry On From Your Phone

*Part 4 of 5 in the Agent Client Protocol series. The full series, diagrams and runnable lab are [on GitHub](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md).*

*In Part 3, Maya switched agents in one trip planner on her laptop. Now she wants to step away from the desk and keep going from her phone. This part shows where the chat really lives, how to pair a phone on the same Wi-Fi, and what works with the simulator, Claude Code and Codex.*

You need the lab from [Part 3](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/README.md) and a phone on the same Wi-Fi as your computer. The main walkthrough uses the simulator, so you don't need an AI account. Claude Code and Codex are optional, and you only need one of them.

## Where the chat lives

When Maya types in the trip planner, her words don't go from the browser to the agent. They go to the **relay**, the `bridge.py` program from Part 3. The relay holds every chat, starts the agents and talks ACP to them. The browser only shows what the relay tells it.

![On Maya's laptop, a browser tab talks to the relay over the web, and the relay talks ACP over a pipe to the simulator, Claude Code or Codex. A phone on the same Wi-Fi also talks to the relay, over HTTPS after pairing. The chat lives in the relay, not in any screen.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/diagrams/01-screens.png)

That has two consequences:

- **Any screen can show the same chat.** A second browser tab, or a phone, asks the relay for the chats and gets the same ones.
- **Closing a screen doesn't stop the work.** If Maya closes the laptop tab halfway through a turn, the agent keeps working, and the next screen she opens shows the result.

ACP doesn't change in any of this. The relay still talks to each agent exactly as in Part 2. The phone talks to the relay over an ordinary secure web connection, which is our design, not part of ACP.

## Try it with two tabs first

You can see the idea before you touch a phone.

1. Start the lab and plan the weekend in the simulator chat, as in Part 3.
2. Copy the private link from the terminal and open it in a second browser tab. The same chat is there, with the same plan.
3. In the second tab, send **Swap day 2 and day 3**. The first tab updates too.
4. Close both tabs, then open the link again. The chats are still there, because the relay never stopped.

The chats end only when you stop the lab with Ctrl+C. The trip folder stays even then.

## Pair your phone

The private link gives full control of every chat, so the lab never shows it to the phone. A phone gets its own short-lived access through **pairing**.

![Four steps. 1, laptop: Connect phone shows a QR code, single-use for two minutes. 2, phone: scan it and open it in the browser, checking the certificate. 3, both: compare six digits. 4, laptop: Approve phone, which gives access for up to one hour.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/diagrams/02-pairing.png)

1. On the laptop, choose **Connect phone**. Pick the address of your Wi-Fi adapter, usually `192.168.x.x` or `10.x.x.x`, and choose **Show QR code**.

![The Connect your phone dialog on the laptop shows a QR code, says to keep the window open for approval, and counts down from 118 seconds.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/images/laptop-qr.png)

2. Scan the code with your phone's camera and open the link in the browser. The browser will warn about the certificate, because the lab makes a temporary one. Check it against the fingerprint under **Address and certificate details** on the laptop before you continue. If your phone can't show the fingerprint, use [Tailscale instead](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md#away-from-home).
3. The phone shows six digits. The laptop shows six digits too.

![The phone shows Check these digits, with the number 387643, and asks you to approve on the computer.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/images/phone-digits.png)

4. If the digits match, choose **Approve phone** on the laptop. If they don't, or you didn't scan anything, choose **Cancel pairing**.

![The laptop shows the same six digits, 387643, with an Approve phone button and the warning to approve only if the digits match the phone.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/images/laptop-approve.png)

Each step closes a gap. The QR code works once and only for two minutes, so a photo of it is useless later. The digits prove that the phone you're holding is the one that scanned it. The approval on the laptop means nobody can join from the phone side alone.

## Carry on from the phone

On the phone, tap **☰ Chats** and pick the Dhaka chat. You see the plan the laptop made. Now send **Read dhaka-plan.docx and swap day 2 and day 3** from the phone.

![On the phone, the simulator chat shows the original plan, then the swap request sent from the phone, then the new plan with Gulshan on Saturday and Shahbag on Sunday, saved to dhaka-plan.docx.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/images/phone-swap.png)

Look back at the laptop. It shows the same request and the same answer, and the file time under **Trip folder** has changed. Both screens are views of one chat in the relay.

![The laptop shows the same chat, including the swap the phone sent, and the trip folder lists dhaka-plan.docx with a new time.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/images/laptop-after.png)

When you finish, choose **Manage phone → Disconnect phone** on the laptop. The phone's page goes blank at once and asks for a new code. Access also ends after one hour, or when the lab stops.

## With Claude Code or Codex

Everything above works the same way with a real agent. You only need one of them. Set it up as in [Part 3](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md#claude-code-codex-and-kiro-cli), then try the scene this part is about: start the work at the desk and finish it on the sofa.

- **Neither**: Set up once, in a terminal on the laptop: Nothing; Then in the lab: Use the simulator, as above
- **Claude Code**: Set up once, in a terminal on the laptop: Install Claude Code and Node.js 22+, then `claude auth login`; Then in the lab: **＋ New chat → Claude Code → Connect & verify**
- **Codex**: Set up once, in a terminal on the laptop: Install Codex CLI and Node.js 22+, then `codex login`; Then in the lab: **＋ New chat → Codex → Connect & verify**
- **Both**: Set up once, in a terminal on the laptop: Both of the above; Then in the lab: Open one chat for each, and switch between them from either screen

The agent always runs on the laptop, with the laptop's sign-in. The phone never sees a password or a key, and it can't start an agent you haven't set up on the laptop.

Then:

1. On the laptop, open the live chat and send: "Read dhaka-plan.docx and add one food stop to each day. Save it as dhaka-plan.docx."
2. Close the laptop tab while the agent is still working.
3. On the phone, open the same chat. It shows the agent running and then finishing.
4. From the phone, ask a follow-up: "Which food stop did you add on day 1? One sentence."

We ran exactly this with both agents. Claude Code was still reading the file when we closed the laptop tab. The phone picked up the chat mid-turn, showed it finish, and got an answer to the follow-up from the same session.

![On the phone, the Claude Code chat shows Running, two finished tool calls and the note I'll look at the file first, after the laptop tab was closed.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/images/phone-claude-running.png)

![Later, the same phone chat shows Claude Code's three food stops and its answer to the follow-up sent from the phone: lunch at Hajir Biriyani in Nazira Bazar.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/images/phone-claude-followup.png)

Codex did the same, and it added its stops to the file Claude Code had already changed, because both work in the same trip folder.

![On the phone, the Codex chat shows it added a food stop to each day, saved dhaka-plan.docx, and answered the phone's follow-up: dessert and lassi at Beauty Lassi in Nazira Bazar.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/04-screens/images/phone-codex-followup.png)

### When an agent asks a question

Sometimes an agent stops and asks before it acts. In one of our runs, Kiro CLI asked permission before it deleted and rebuilt `dhaka-plan.docx`, and offered four choices: **Allow**, **Always allow**, **Deny** and **Always deny**. The relay showed that question with buttons on every open screen, and it waited until one of them answered.

This is where a phone helps most: you can answer from wherever you are. If two screens answer at the same moment, only the first answer reaches the agent, and the other screen sees that the question is gone. In the same run, Claude Code and Codex didn't ask at all. Whether to ask is each agent's own choice.

## Keep it safe

A paired phone can read every chat and tell your agents to act, so treat it like your keyboard.

- **Pair only your own phone**, on your own Wi-Fi. Guest networks often block it anyway.
- **Never ignore a certificate warning you can't check.** Use Tailscale instead.
- **Never forward ports 8765 or 8766 on your router.** The lab is for one person on a trusted network, not a public website.
- **Disconnect when you're done.** It takes one tap, and it ends access at once.
- **The laptop must stay awake.** The relay, the agents and the trip folder all live there. If the laptop sleeps, the phone loses the chat until it wakes up.

## Away from home

Same Wi-Fi is the simplest setup. To use the phone elsewhere, or if your phone can't check the temporary certificate, the lab supports [Tailscale](https://tailscale.com/kb/1312/serve), a private network between your own devices with a trusted HTTPS address. The [lab guide](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md#remote-access-with-tailscale) has the steps. Pairing works exactly the same, with the same QR code, digits and approval.

## Look inside

### Under the hood: one snapshot for every screen

Each screen keeps a WebSocket open to the relay. Whenever anything changes, the relay sends every screen the same snapshot: the trip folder, its files and every chat with its history, its current answer and any open questions. A screen that connects late gets the latest snapshot straight away, so it never needs the agent to repeat anything. See `Workspace.snapshot` and the `events` route in [bridge.py](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/bridge.py).

### Under the hood: first answer wins

When an agent sends `session/request_permission`, the relay stores it under a random one-time key and shows it on every screen. `Bridge.decide` checks the key and the chosen option, then removes the question and sends the answer, with nothing in between that could let a second answer slip through. A late answer finds the key gone and gets HTTP 409. The test `check_api.py` sends two different answers at the same moment and checks that exactly one reaches the agent.

### Under the hood: what pairing creates

[pairing.py](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/pairing.py) opens a second listener on port 8766 only while you pair or a phone is connected, with a temporary certificate for the address you chose. The QR code holds a one-time ticket. When the phone redeems it, the relay makes the six digits and a separate secret for that phone. The secret works only after you approve on the laptop, only on port 8766, and only for one hour. The phone can use chats but can't start pairing or change the phone settings. Disconnecting closes the listener and every phone connection.

## What's next

- **1. [Switch the agent](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/01-bridge/README.md)**: How can one app switch between agents?
- **2. [What happens when you switch](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/README.md)**: What does the app actually say to the agent, and why doesn't the next agent remember?
- **3. [Lab: one app, three agents](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/README.md)**: Can I try it with real agents?
- **4. This article**: Can I start on my laptop and carry on from my phone?
- **5. [How it's built](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/05-design/README.md)**: How is the lab designed?

---

*Sources: [ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [Tool calls and permission requests](https://agentclientprotocol.com/protocol/v1/tool-calls) · [Transports](https://agentclientprotocol.com/protocol/v1/transports) · [Tailscale Serve](https://tailscale.com/kb/1312/serve)*

---

*Originally published on GitHub as part of [TechTalk](https://github.com/codesniffer/tech-talk). Read the [whole series](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md) or [run the lab](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md) yourself.*
