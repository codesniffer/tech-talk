# What Really Happens When You Talk to an AI Agent?

**Part 2 of 3** · [Part 1 · One trip, three screens](../01-bridge/README.md) | [Series index](../README.md) | [Part 3 · Build your own ACP relay](../03-hands-on/README.md)

**12 min · 7 figures · Technical details are in optional "Under the hood" boxes**

*Maya's phone should have buzzed at 08:50. This time we follow her trip plan message by message, find out why it didn't, and fix it.*

At the end of [Part 1](../01-bridge/README.md), Maya asked an agent to plan a weekend in Dhaka and save it as `dhaka-plan.docx`. She closed her laptop and left for the airport. The agent reached its question, "May I save dhaka-plan.docx?", and waited for her answer. Her phone stayed silent.

In this part, we replay that morning. Each section starts with what Maya sees, then shows what the programs said to each other. If you want the exact messages, open the **Under the hood** boxes. You can skip every one of them and still follow the story. All the messages also sit in one file, the [11-message trace](trace.jsonl).

## The cast

Three kinds of program take part.

<p align="center"><img src="diagrams/01-relay.png" width="620" alt="Terminal, phone and browser talk to a relay over a web API. The relay talks ACP to Kiro CLI directly, to Codex through codex-acp, and to Claude Code through claude-agent-acp."></p>

- **Maya's screens.** Her terminal, phone and browser. They talk only to the relay.
- **The relay.** A small server that keeps her conversation alive and passes messages in both directions. To the agent, it is the app. It speaks ACP.
- **The agents.** [Kiro CLI](https://kiro.dev/docs/cli/acp/) speaks ACP itself. [Codex](https://github.com/zed-industries/codex-acp) and [Claude Code](https://github.com/zed-industries/claude-agent-acp) join through adapters.

The relay is our design. ACP covers only the line between the relay and an agent. The ACP documentation says full support for agents running on a remote server is [still a work in progress](https://agentclientprotocol.com/get-started/introduction).

## 08:30 · Maya presses Enter

Maya types in her terminal:

> Plan a weekend in Dhaka from my saved places. Save it as dhaka-plan.docx.

On the server, the relay starts the agent and they get acquainted. It takes four short steps, all before her request goes anywhere.

<p align="center"><img src="diagrams/02-setup.png" width="620" alt="Four steps before the first prompt: initialize, authenticate if needed, session/new for /work/dhaka-trip returning s-dhaka, and session/prompt."></p>

1. **Hello.** The two programs agree on a protocol version and say which optional features they support. This agent says it can reload old conversations.
2. **Sign-in, if needed.** This agent is already signed in, so the step is skipped.
3. **Open a conversation.** The relay names the folder to work in, `/work/dhaka-trip`. The agent replies with a conversation ID, `s-dhaka`.
4. **Send the request.** Maya's words go to the agent as request number **7**.

Number 7 matters. From here until the agent says "finished," request 7 is open. Everything that follows belongs to it. That stretch of work is called a **turn**.

<details>
<summary><strong>Under the hood · the first four messages</strong></summary>

ACP uses [JSON-RPC 2.0](https://www.jsonrpc.org/specification). Each message is one line of JSON. There are three kinds.

| Kind | Has a `method`? | Has an `id`? | Needs a reply? |
| --- | --- | --- | --- |
| Request | yes | yes | yes, with the same `id` |
| Response | no | yes | no |
| Notification | yes | no | no |

The hello, and the agent's answer:

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":1,"clientCapabilities":{}}}
{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":1,"agentCapabilities":{"loadSession":true},"authMethods":[]}}
```

`loadSession: true` is the "I can reload old conversations" promise. An empty `authMethods` list means no sign-in step. The relay offers no optional services, and that doesn't limit what the agent process can touch, so we give it a folder of copies.

Opening the conversation:

```json
{"jsonrpc":"2.0","id":2,"method":"session/new","params":{"cwd":"/work/dhaka-trip","mcpServers":[]}}
{"jsonrpc":"2.0","id":2,"result":{"sessionId":"s-dhaka"}}
```

The relay chose the folder from projects Maya's account may use. A phone must never be able to send an arbitrary server path. The empty `mcpServers` list is where tools from the [Model Context Protocol](https://modelcontextprotocol.io/) would go, such as a service that looks up opening hours.

Request 7:

```json
{"jsonrpc":"2.0","id":7,"method":"session/prompt","params":{"sessionId":"s-dhaka","prompt":[{"type":"text","text":"Plan a weekend in Dhaka from my saved places. Save it as dhaka-plan.docx."}]}}
```

See [Initialization](https://agentclientprotocol.com/protocol/v1/initialization) and [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup).

</details>

## 08:35 · The agent gets to work

Maya closes her laptop. On the server, the agent keeps going.

It sends her request to its model, which suggests reading her saved places. A tool reads `saved-places.csv`. The model drafts three days around Old Dhaka, Lalbagh Fort and a boat on the Buriganga. Then the agent wants to save the file.

Before it does, it sends two messages:

1. **A progress note:** "Starting: Save dhaka-plan.docx." This needs no reply. The app can show a row with a spinner.
2. **A question:** "May I save dhaka-plan.docx?" with two buttons, **Allow once** and **Reject**. This one is request number **91**, and the agent will not continue until it gets an answer.

So two requests are now open at once. Request 7 is the relay's: "plan my weekend." Request 91 is the agent's: "may I save?" The agent is the one asking this time.

<details>
<summary><strong>Under the hood · the progress note and the question</strong></summary>

The progress note is a notification. It has no `id`.

```json
{"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"s-dhaka","update":{"sessionUpdate":"tool_call","toolCallId":"save-1","title":"Save dhaka-plan.docx","kind":"edit","status":"pending"}}}
```

`save-1` names this action. Later updates for `save-1` should change the same row on screen, not add a new one.

The question is a request from the agent to the relay:

```json
{
  "jsonrpc": "2.0",
  "id": 91,
  "method": "session/request_permission",
  "params": {
    "sessionId": "s-dhaka",
    "toolCall": { "toolCallId": "save-1", "title": "Save dhaka-plan.docx" },
    "options": [
      { "optionId": "allow-once",  "name": "Allow once", "kind": "allow_once" },
      { "optionId": "reject-once", "name": "Reject",     "kind": "reject_once" }
    ]
  }
}
```

Each identifier has one job.

| Identifier | Tells the relay |
| --- | --- |
| `s-dhaka` | Which conversation |
| `7` | Which request is still waiting for "finished" |
| `save-1` | Which progress row to update |
| `91` | Which question Maya is answering |

See [Tool calls](https://agentclientprotocol.com/protocol/v1/tool-calls).

</details>

## 08:50 · Why the phone stayed silent

Maya's phone should buzz now. In the first version of the relay, it doesn't.

The first relay was written to do one thing at a time. It sent request 7, then waited for the answer to 7. While it waited, it didn't look at anything else. Request 91 arrived and sat unread.

That left two programs waiting for each other:

- the agent was waiting for an answer to 91,
- and the relay was waiting for an answer to 7.

The fix is to change how the relay listens. It must read **every** message the moment it arrives and sort it, even while it is waiting for something else.

<p align="center"><img src="diagrams/03-dispatcher.png" width="620" alt="An incoming message is sorted by whether it has an id and a method. A reply wakes the code waiting for it. An update goes to the screen. A question goes to Maya while the reader keeps reading."></p>

- A **reply** wakes up whatever was waiting for it.
- An **update** goes straight to Maya's screens.
- A **question** goes to Maya, and the relay goes back to reading at once. It never sits and waits for a person.

That sorting loop is called a **dispatcher**. With it in place, request 91 reaches Maya's phone while request 7 stays open.

<p align="center"><img src="diagrams/04-turn.png" width="620" alt="The relay sends request 7. The agent sends updates, then request 91. The relay answers 91 with Allow once while 7 is still open. More updates follow, then the agent answers 7 with end_turn."></p>

Look at the two bars on the sides. Request 91 opens and closes while request 7 is still open. That's normal in ACP, and the relay has to expect it.

<details>
<summary><strong>Under the hood · the bug and the dispatcher</strong></summary>

The first relay, in three lines:

```python
send(prompt)                        # request 7
reply = read_until_response(7)      # stuck here; request 91 is never read
handle_other_messages()
```

The dispatcher:

```python
async for message in connection:
    if is_response(message):          # id, no method
        resolve_outgoing_request(message)
    elif is_notification(message):    # method, no id
        enqueue_session_update(message)
    else:                             # method and id: a request for us
        schedule_incoming_request(message)
```

The last line hands the question to a separate task and returns to the loop. If the only reader waited for Maya's finger, every other conversation on that connection would freeze too.

Three things to test even with an [ACP library](https://agentclientprotocol.com/libraries/python):

- Register a request before you send it. A fast agent can reply before your next line runs.
- Track your requests and the agent's requests separately. The agent may also use `7` for one of its own.
- Keep each conversation's events in order. If "finished" overtakes queued text, Maya sees "Done" next to an empty answer.

</details>

## 08:50 again · Allow once

With the fixed relay, the phone buzzes. Maya is in the taxi. She checks the folder and the file name, and taps **Allow once**.

The relay sends her choice to the agent, tagged with 91 so the agent knows which question it answers. Request 91 is now closed. Request 7 is still open, because the agent hasn't finished.

This works because the relay and the agent run on a server, not on her laptop. The laptop was only one way in. If the laptop had been running both programs, closing it would have stopped everything, however good her phone signal.

<details>
<summary><strong>Under the hood · the reply, and how the phone reaches the relay</strong></summary>

```json
{"jsonrpc":"2.0","id":91,"result":{"outcome":{"outcome":"selected","optionId":"allow-once"}}}
```

The relay sends back the `optionId` the agent offered for that button. A different agent might use different IDs, so the relay returns what it received and never guesses.

How the phone talks to the relay is our design, not ACP. In ours, the phone fetches the conversation over HTTPS, a secure WebSocket carries live updates while the app is open, and a push notification wakes it when it isn't. Part 3 builds this and covers the network and sign-in setup.

</details>

## 09:05 · Two screens, one question

At the gate, Maya opens her laptop to check email. The laptop wakes up still showing the old dialog: "May I save dhaka-plan.docx?" Out of habit, she clicks **Allow once** again.

The agent asked one question. It must get exactly one answer.

<p align="center"><img src="diagrams/05-race.png" width="620" alt="The phone sends Allow once and the woken laptop sends Allow once from an old dialog. The relay checks request 91. The first answer to arrive sends one reply. The later one finds the question already answered and is ignored."></p>

The relay keeps a record of every open question. The first valid answer it records closes the question, and only that one goes to the agent. The laptop's click arrives second, finds the question already answered, and the laptop's screen refreshes to show the decision. If the two screens had disagreed, the same rule would decide: the first answer recorded wins.

<details>
<summary><strong>Under the hood · first answer wins</strong></summary>

The relay creates a one-time `decision_id` for request 91. Before accepting an answer, it checks the signed-in user, the project, the live connection and the options the agent offered. Then it makes one conditional update:

```sql
UPDATE decisions
SET state = 'decided', option_id = :choice
WHERE decision_id = :decision
  AND state = 'pending'
RETURNING decision_id;
```

Only the handler that gets a row back sends the ACP reply.

One gap remains. If the server loses power between recording the choice and sending it, the relay knows what Maya chose but not whether the agent received it. For a trip plan, that is an annoyance. For an agent that changes records, it is the question that matters most.

</details>

## 09:10 · The plan arrives, then "finished"

The save completes. The spinner next to "Save dhaka-plan.docx" turns into a check mark. Then the plan appears on Maya's screens in pieces:

> Day 1: Old Dhaka, Lalbagh Fort and a biryani lunch. Saved to dhaka-plan.docx.

Last, the agent answers request 7. That answer contains one thing:

```json
{"jsonrpc":"2.0","id":7,"result":{"stopReason":"end_turn"}}
```

Look for the plan in it. It isn't there. The plan came earlier, as updates. "Finished" only says the turn is over.

That has a practical consequence. A relay that saved only the final answer would have proof the work finished and no copy of the work.

At 09:15 Maya opens the browser and asks, "Can we swap day 2 and day 3?" That starts a new turn in the same conversation, `s-dhaka`, and the agent remembers the plan.

<details>
<summary><strong>Under the hood · the last two updates</strong></summary>

```json
{"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"s-dhaka","update":{"sessionUpdate":"tool_call_update","toolCallId":"save-1","status":"completed"}}}
{"jsonrpc":"2.0","method":"session/update","params":{"sessionId":"s-dhaka","update":{"sessionUpdate":"agent_message_chunk","content":{"type":"text","text":"Day 1: Old Dhaka, Lalbagh Fort and a biryani lunch. Saved to dhaka-plan.docx."}}}}
```

A longer answer arrives as many `agent_message_chunk` updates, added in order. See [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn).

</details>

## 09:20 · Same question, different agent

Boarding is delayed. Maya opens the dropdown from Part 1, picks Codex, and asks the same question.

<p align="center"><img src="diagrams/06-three-sessions.png" width="620" alt="The relay connects to three agents, each with its own conversation: s-dhaka for Kiro CLI, which knows Maya&#x27;s first request, and empty conversations for Codex and Claude Code."></p>

Behind the dropdown, the relay repeats the morning's steps with Codex: hello, open a conversation, send the request. Codex may support different features. For example, it might not be able to reload old conversations, so the relay checks what each agent says and hides what that agent can't do.

Codex knows nothing about her conversation with Kiro CLI. Conversations don't move between agents. If Maya wants Codex to build on the first plan, she pastes a summary into her new request. That has an upside: she decides exactly what the second agent sees.

Comparing the answers is also a cheap check. If all three agents put Lalbagh Fort on day 1, that is a mild signal. If only one recommends a particular restaurant, she can look it up before she goes.

## When something stops halfway

Not every turn ends neatly. Four different things can stop, and each needs a different response.

<p align="center"><img src="diagrams/07-recovery.png" width="620" alt="Four cases: the phone lost signal, Maya pressed Stop, the agent program exited, and you can&#x27;t tell what finished."></p>

- **Her phone loses signal** on the jet bridge. Nothing is lost, because the conversation lives on the server. When the phone reconnects, the relay sends it everything it missed.
- **She presses Stop** because the plan is heading the wrong way. The relay tells the agent to cancel. The agent stops and answers request 7 with "cancelled" instead of "finished." Any open question closes, and its buttons disappear from every screen. Stopping doesn't undo work that already finished.
- **The agent program crashes.** The relay restarts it. If the agent said at hello that it can reload conversations, the relay asks it to reload `s-dhaka`, and the history comes back. A replayed "saved the file" is a record. It is not permission to save again.
- **Nobody can tell what finished.** Check the real result before retrying. Here, that means looking in the trips folder for `dhaka-plan.docx` and opening it. The conversation tells you what the agent meant to do. The folder tells you what happened.

<details>
<summary><strong>Under the hood · cancel and reload</strong></summary>

- **Stop** is a `session/cancel` notification with the session ID. The agent then answers the original `session/prompt` with `stopReason: "cancelled"`. Any open `session/request_permission` must be answered with the `cancelled` outcome.
- **Reload** is a `session/load` request with the saved `sessionId`, the `cwd` and the `mcpServers`. The agent replays the conversation as `session/update` notifications before it answers, so the relay must rebuild the screen without adding duplicates.
- **Reconnecting screens** is the relay's job, not ACP's. If you number events to track what each screen has seen, those numbers belong to your relay.

See [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) and [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup).

</details>

## Back to Maya

Maya boards with a plan on her phone. Here is what each part did:

- **ACP** gave the relay and each agent the same messages: a labeled question with real buttons, progress that updates in place, and a clear "finished."
- **The relay** kept the conversation alive on a server, sent the question to whichever screen she had, and accepted exactly one answer.
- **The dispatcher** kept reading while she decided. That was the missing piece behind Part 1's silent phone.
- **The dropdown** gave her a second and third opinion, each in its own conversation.

ACP didn't make any agent's plan right. It made each agent's work visible and each decision Maya's to make.

## Next up · Build the relay

In [Part 3](../03-hands-on/README.md), you run a small Python relay with a web page. The relay lives in a file called `bridge.py`. You start with a simulated agent, so you can reproduce the silent phone without an account, then answer from a second screen.

Until then, try one thing with the [trace](trace.jsonl). Cover the last line. Can you read the plan? Can you prove the turn finished? Now uncover it and cover the line above. Your answers swap.

### Protocol references

[ACP introduction](https://agentclientprotocol.com/get-started/introduction) · [Initialization](https://agentclientprotocol.com/protocol/v1/initialization) · [Session setup](https://agentclientprotocol.com/protocol/v1/session-setup) · [Prompt turn](https://agentclientprotocol.com/protocol/v1/prompt-turn) · [Tool calls](https://agentclientprotocol.com/protocol/v1/tool-calls) · [JSON-RPC 2.0](https://www.jsonrpc.org/specification)

---

[Previous · Part 1](../01-bridge/README.md) | [Next · Part 3 hands-on lab](../03-hands-on/README.md)
