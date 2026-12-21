# Lab: One App, Three Agents, One Folder

*Part 3 of 5 in the Agent Client Protocol series. The full series, diagrams and runnable lab are [on GitHub](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md).*

[Start the lab](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md#start) · [Real agents](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md#claude-code-codex-and-kiro-cli) · [Troubleshooting](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md#troubleshooting)

*In [Part 1](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/01-bridge/README.md), Maya switched from Claude Code to Codex to Kiro CLI in one app, and every agent worked on the same trip folder. In [Part 2](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/README.md), we followed the messages behind that switch. Now you run the app yourself: plan the weekend with one agent, switch to another, and see for yourself what carries over and what doesn't.*

You need a browser and either [uv](https://docs.astral.sh/uv/getting-started/installation/) or Python 3. The first half uses a built-in **simulator**, a small scripted agent that needs no AI account. The second half is optional and uses the real agents, if you have them.

## What runs when you start the lab

The [lab folder](https://github.com/codesniffer/tech-talk/tree/main/llms/agent-client-protocol/03-hands-on/lab) holds a small web app and the program behind it. When you start it, four things work together.

![The browser talks to the relay, bridge.py, over the web. The relay starts one agent per chat and talks ACP to it over a pipe: the simulator, Claude Code through claude-agent-acp, Codex through codex-acp, or Kiro CLI with kiro-cli acp. Every agent reads and writes the same trip folder, which holds saved-places.csv and dhaka-plan.docx.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/03-hands-on/diagrams/01-lab.png)

- **Trip planner page**: File: [index.html](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/index.html); What it does: The chat screen you use in the browser. It never talks to an agent directly.
- **Relay**: File: [bridge.py](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/bridge.py); What it does: The ACP app from Part 2. It starts an agent for each chat, sends your questions and passes the agent's updates to the page.
- **Simulator**: File: [agent.py](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/agent.py); What it does: A scripted agent that speaks ACP. It reads and writes the trip folder like a real agent, but follows a fixed script with no AI model.
- **Trip folder**: File: `lab/trip/`; What it does: One folder that every chat works in. It starts with [saved-places.csv](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/data/saved-places.csv), a list of eight invented places in three areas of Dhaka.

The relay is called a relay because it passes messages in both directions: from the page to the agent, and from the agent back to every open page.

## Start the lab

Download the repository and open the [lab folder](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md#start). On Windows, double-click **Start.cmd**. On macOS, double-click **Start.command**. On Linux, run `sh Start.command`. With uv installed, one command works on all three.

```sh
uv run --locked bridge.py
```

The terminal prints two lines: the trip folder's location and a private link. The browser opens that link for you. Leave the terminal running, and stop the lab later with Ctrl+C.

The page has three areas. The chat is in the middle. The left side lists your chats under **Sessions** and the files in the trip folder under **Trip folder**. The line under the message box shows the agent's name and its session ID, the code from Part 2 that names this conversation.

## Plan with the simulator

The first chat is already a simulator chat.

1. Choose **Plan the weekend**, then **Send**.
2. Watch two rows appear under the answer: "Read saved-places.csv" and "Write dhaka-plan.docx", each with a check mark.
3. Look at the left side. `dhaka-plan.docx` is now in the trip folder.

Now choose **Inspect ACP**. This shows every message between the relay and the simulator, in order. It's the sequence from Part 2: `initialize`, `session/new`, then `session/prompt`, followed by `tool_call` and `tool_call_update` for each file, the answer in `agent_message_chunk` pieces, and the response that ends the turn.

![The ACP message log for a simulator chat. It lists initialize #1, session/new #2, session/prompt #7, then tool_call and tool_call_update updates, several agent_message_chunk updates and response #8.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/03-hands-on/images/sim-acp.png)

The numbers after `#` are request IDs. The relay numbers its questions from 7, so `#7` is your first question and `#8` your second.

## Switch to a second agent

Now do what Maya did in Part 1: switch agents and keep the work.

1. Choose **＋ New chat**, pick **Simulator** and choose **Create chat**. The relay starts a second simulator program and opens a new session. Look under the message box: the session ID is different.
2. Choose **What did I ask you before?** and send it. The new agent says this is a new conversation and it has no earlier messages.
3. Choose **Swap day 2 and day 3** and send it. The agent reads `dhaka-plan.docx`, swaps the two days and saves the file again.

![A second simulator chat. Asked what it was told before, it says it has no earlier messages and can read the files in the folder. Asked to swap day 2 and day 3, it reads dhaka-plan.docx, puts Gulshan on Saturday and Shahbag on Sunday, and saves the file.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/03-hands-on/images/sim-swap.png)

The second agent never saw your first chat, yet it changed the right plan. It learned about the plan from the file, not from the chat. That's the lesson from Parts 1 and 2 in action: **the chat stays with the agent that had it, and the folder is what every agent shares.**

You can switch back to the first chat in the sidebar at any time. Each chat keeps its own agent running, so the first simulator still remembers what you asked it.

## Change the evidence

A scripted agent that always printed the same plan would look perfect on the first run. To check that the simulator really reads the folder, change the file it reads. Open `trip/saved-places.csv` in a text editor or spreadsheet.

- **Type `Friday` in the last column of Ahsan Manzil**: Ahsan Manzil moves to Saturday, with a note saying why
- **Add `Lalbagh Fort,Old Dhaka,` as a new last line**: Lalbagh Fort appears once, with a note about the repeat
- **Delete the two Gulshan rows**: Day 3 becomes a free day

After each change, ask any simulator chat to plan the weekend again. Delete the `trip` folder when you want to start over, and the lab creates a fresh one the next time it starts.

The places are invented. Before a real trip, check opening days with the places themselves. A planner can only be as right as the list it reads, and that's true of a real agent too.

## Switch between real agents

This part is optional. It repeats Maya's story from Part 1 with real agents: Claude Code writes the plan, Codex cuts the walking and Kiro CLI adds a boat ride, all in the same folder.

Each agent uses its own sign-in, which you set up once in a terminal on the same computer. You don't need all three, and the [setup guide](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md#claude-code-codex-and-kiro-cli) has the details.

- **[Claude Code](https://code.claude.com/docs/en/quickstart)**: Sign in with: `claude auth login`; How the relay starts it: Through the [claude-agent-acp](https://github.com/zed-industries/claude-agent-acp) translator. Needs Node.js 22+.
- **[Codex](https://developers.openai.com/codex/cli/)**: Sign in with: `codex login`; How the relay starts it: Through the [codex-acp](https://github.com/zed-industries/codex-acp) translator. Needs Node.js 22+.
- **[Kiro CLI](https://kiro.dev/docs/cli/)**: Sign in with: `kiro-cli login`; How the relay starts it: Directly, with `kiro-cli acp` ([Kiro's ACP guide](https://kiro.dev/docs/cli/acp/))

Real agents can run commands and change files on your computer, and their requests to the AI model may cost money. Use a test computer or a spare user account, and keep only sample data in the trip folder.

To start a real agent, choose **＋ New chat**, pick the agent and choose **Connect & verify**. Before the chat opens, the relay sends the agent one short test question: "Reply with exactly ACP_OK." This proves the agent can reach its AI model, not just start up. Remember that question, because it comes back later.

Then send these, each in a new chat with a different agent:

1. **Claude Code:** "Plan a weekend in Dhaka from saved-places.csv, one area per day. Save it as dhaka-plan.docx."
2. **Codex:** "Read dhaka-plan.docx and cut the walking. Save it as dhaka-plan.docx."
3. **Kiro CLI:** "Read dhaka-plan.docx and add an evening boat ride on the Buriganga. Save it as dhaka-plan.docx."

Before each one, try "What did I ask you before?" too.

### What we saw with real agents

We ran exactly those prompts through this lab. Agents choose their own steps, so your run will differ.

**Claude Code** read the list and wrote a Word file with a two-day plan: Old Dhaka on Saturday and Shahbag on Sunday. It moved Gulshan into an "if you have a third day" section instead of dropping it, and pointed out that the `closed_on` column was empty. When we ran the same prompt earlier, it planned three days instead.

![Claude Code's answer in the lab. It explains that the CSV has three areas but a weekend has two days, and that the closed_on column is empty. Below, eight tool calls include writing a script to /tmp/make_dhaka_plan.py and running it.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/03-hands-on/images/claude.png)

**Codex** opened `dhaka-plan.docx`, the file Claude Code had just written, and found the walking in it: a walk through Old Dhaka, the walk between Shahbag sights, and the Hatirjheel lake walk. It replaced each with a rickshaw, a car or a lakeside drive, checked the file and saved it. The word "walk" appeared six times in Claude Code's file and not once in Codex's version.

![Codex's answer in the lab. It describes finding walking elements in the plan and replacing them with rickshaw, car or lakeside drive, then saving dhaka-plan.docx. Below, eight tool calls, most of them short Python scripts.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/03-hands-on/images/codex.png)

**Kiro CLI** read the updated plan and noticed it already had a boat ride on the Buriganga at Sadarghat in the afternoon. It added a separate evening ride after it, then pointed out that the old text still called the afternoon ride "the best end to the day" and offered to merge the two rides or move one.

![Kiro CLI's answer in the lab. It added an evening boat ride on the Buriganga to day 1, says the existing Sadarghat ride now overlaps, and offers two alternatives. It mentions a backup saved at /tmp/dhaka-plan.backup.docx. Below, four tool calls.](https://raw.githubusercontent.com/codesniffer/tech-talk/main/llms/agent-client-protocol/03-hands-on/images/kiro.png)

And "What did I ask you before?" got the same answer from all three: "You asked me to reply with exactly ACP_OK." That was the relay's test question, which really was the only earlier message in each agent's session. None of them knew what Maya had asked the other agents.

Four lessons from these runs:

- **Each agent remembers only its own session.** Even the relay's hidden test question counts as part of the chat. What Claude Code was told stayed with Claude Code.
- **The folder carried the work.** Codex and Kiro CLI each started by reading the plan the previous agent wrote, and that was enough to make sensible changes.
- **The folder is a starting point, not a fence.** Claude Code wrote a helper script to `/tmp/make_dhaka_plan.py`, and Kiro CLI saved its backup to `/tmp/dhaka-plan.backup.docx`. Both are outside the trip folder. ACP tells the agent which folder to work in, but only a sandbox can stop it from going elsewhere.
- **Read the file, not just the reply.** The same prompt gave a three-day plan one time and a two-day plan the next. Open `dhaka-plan.docx` after each agent and check what changed.

None of the agents asked for permission before writing in these runs. They already had access to the folder, and asking is each agent's own choice. If an agent does ask, the relay shows the question with buttons, and you answer it in the chat.

## Look inside the relay

You can skip this section and still finish the lab. It points to the few places in [bridge.py](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/bridge.py) where the ideas from Part 2 live.

### Under the hood: one folder, one session per chat

`Workspace` holds the trip folder and every open chat. When you create a chat, `Workspace.create` makes a new `Bridge`, and each `Bridge` starts exactly one agent program. `Bridge.start` then sends `initialize` and `session/new` with the same `cwd` for every chat:

```python
hello = await self.call(1, "initialize", protocolVersion=1, clientCapabilities={})
session = await self.call(2, "session/new", cwd=str(cwd), mcpServers=[])
```

So two chats share files but never a session, which is exactly what you saw when you asked "What did I ask you before?".

### Under the hood: reading the pipe

`Bridge.read` reads the agent's output one line at a time, because each ACP message is exactly one line. A single read from a pipe can hold half a message or several, so the relay waits for the end of the line before it parses anything. This is also why an agent must never print anything else, such as "Ready!", to its normal output.

`Bridge.dispatch` then sorts every message by its fields. A reply wakes up the code that sent the request. A `session/update` changes the chat on screen. A request from the agent, such as a permission question, is stored and shown with buttons, and the relay goes straight back to reading. Kiro CLI's `_kiro/` messages are notifications the relay doesn't know, so it ignores them.

### Under the hood: when one answer is several messages

Codex often sends a short note ("I'll inspect the document…"), runs some tools and then sends its real answer. Each is a separate message with its own `messageId`. The first version of this relay glued them together as one paragraph, which read as "…same name.I found…". The relay now starts a new paragraph when the `messageId` changes or when a tool call arrives in between:

```python
if self.state["text"] and (self.split or (message and message != self.message)):
    self.state["text"] = self.state["text"].rstrip("\n") + "\n\n"
```

It's a small example of why the exact fields in Part 2 matter: the answer text alone doesn't say where one message ends.

## Run the tests

The tests use only the simulator, so they need no account.

```sh
uv run --locked python -m unittest -v
uv run --locked check_api.py
```

They check that the simulator reads and writes the folder, that a second chat sees the files but not the first chat's messages, that a changed `messageId` starts a new paragraph, that the live check needs a real reply and not just a handshake, and that two answers to the same permission question can't both win.

## What's next

Your trip planner runs on one computer and you use it from one browser. But the relay already keeps every chat alive on its own, whichever page is open. In [Part 4](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md) you'll use that to start on your laptop and carry on from your phone.

- **1. [Switch the agent](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/01-bridge/README.md)**: How can one app switch between agents?
- **2. [What happens when you switch](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/02-protocol/README.md)**: What does the app actually say to the agent, and why doesn't the next agent remember?
- **3. This lab**: Can I try it with real agents?
- **4. [Switch the screen](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/04-screens/README.md)**: Can I start on my laptop and carry on from my phone?
- **5. [How it's built](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/05-design/README.md)**: How is the lab designed?

---

*Sources: [ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup) · [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) · [Transports](https://agentclientprotocol.com/protocol/v1/transports) · [Kiro CLI and ACP](https://kiro.dev/docs/cli/acp/)*

---

*Originally published on GitHub as part of [TechTalk](https://github.com/codesniffer/tech-talk). Read the [whole series](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/README.md) or [run the lab](https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/03-hands-on/lab/README.md) yourself.*
