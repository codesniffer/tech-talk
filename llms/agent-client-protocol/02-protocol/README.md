# What Really Happens When You Talk to an AI Agent?

**Part 2 of 3 · Inside the Agent Client Protocol · 15–18 minute read**

[Part 1 · One trip, three screens](../01-bridge/README.md) | [Series index](../README.md) | [Part 3 · Build your own ACP bridge](../03-hands-on/README.md)

*One dashboard, three coding agents, and a question that has to reach your phone before the morning meeting.*

Last Friday, you walked into a meeting with two numbers. The invoice register said $48,000. The weekly report said $54,000.

In [Part 1](../01-bridge/README.md), you found the extra $6,000. Two imports had picked up the same invoice from North. You also learned why deleting every repeated invoice number would have been an expensive mistake. Another vendor, West, had used the same number for a perfectly good bill.

This Friday, the finance lead has a different question.

> Can we catch this before the report goes out?

You’re about to say yes when the project manager asks whether the same screen could flag tasks counted under two milestones. Then an engineer offers to add a check to the reporting program.

There’s a catch. The analyst who maintains the import script works with Kiro CLI. The engineer who owns the tests uses Codex. A third team uses Claude Code to investigate issues in the dashboard. Each team wants to keep its tools.

By the end of the meeting, someone has drawn a surprisingly modest wish list on the whiteboard.

> Give me one place to see what’s running, what needs my attention, and what finished. If I walk away from my desk, let me pick up where I left off.

Let’s build the design together. We’ll follow one investigation through a proposed dashboard, down to the messages exchanged on the server. The examples use synthetic data. You can read the story straight through or keep the [11-message trace](trace.jsonl) open beside it.

## 1. The first design breaks on the second screen

You start with a web page. You add a text box, a **Compare files** button, and a space for the answer. For the first demo, the server runs one command-line tool and sends its output to the page.

It works. Then you try it on a phone.

Halfway through the comparison, the tool asks whether it can read two files. The question scrolls past in a small terminal window. You want the phone to vibrate once and show two buttons. How does it know that this particular line of text needs a decision?

You could search the output for “Allow.” Try that with a line that says “Allowed file types include CSV.” Now try it with another tool, a different language, or an update that changes the wording.

You’ve just discovered the first thing the dashboard needs. **The software needs to know what kind of message it received.**

![Three interfaces connect separately to Kiro CLI, Codex and Claude Code, creating nine possible pairings.](diagrams/pairings.png)

With a web app, a phone app, and a browser extension, there are nine possible pairings to support. You can share code across them. The awkward part is deciding where to put the knowledge of how each agent starts a conversation, reports work, and asks for permission.

## 2. Put the differences in one place

The Agent Client Protocol, or ACP, grew out of a similar problem in code editors. An editor needs to show what an agent is doing even when someone switches agents. The [ACP project](https://agentclientprotocol.com/) gives editors and agent developers a shared interface.

For our dashboard, we’ll put the ACP client in a service on the team server. We’ll call it the **bridge**.

![The apps share a web API. Below it, the bridge uses ACP to reach three agents, directly or through adapters.](diagrams/bridge.png)

Start at the top. The phone asks the bridge for work you’re allowed to see. The bridge might send back three rows.

| Investigation | Agent | Latest event |
| --- | --- | --- |
| Friday report | Kiro CLI | Waiting for permission |
| Import tests | Codex | Two tests passed |
| Dashboard issue | Claude Code | Reviewing a file |

Those status labels belong to our app. The bridge derives them from the events it receives. Each row belongs to a separate conversation. Opening the Codex row won’t give Codex the files or history from the Kiro row.

Now look below the bridge. Kiro CLI can start in ACP mode with `kiro-cli acp`. The [Codex adapter](https://github.com/zed-industries/codex-acp) and the [Claude Code adapter](https://github.com/zed-industries/claude-agent-acp) translate between ACP and their respective agent interfaces. Each integration still has its own credentials, configuration, and supported features.

An **adapter** handles one agent’s particular interface. The **bridge** knows which person, screen, and conversation should receive a message. That division pays off the day you add a fourth agent. The phone can keep its approval screen.

### Where does MCP fit?

Imagine the finance team replaces the CSV exports with a read-only service that can look up an invoice. The team could make that lookup available to an agent through the [Model Context Protocol](https://modelcontextprotocol.io/), or MCP.

ACP carries your question from the client to the agent. MCP could carry a tool request from the agent to that lookup service. The agent could also use a built-in file reader. We’ll take that simpler route today.

## 3. Give the model a question it can’t answer alone

Ask a model why a report is off by $6,000 without showing it either file. It can offer plausible guesses. Tax, a late adjustment, and a duplicate invoice all fit the facts.

Now give an agent a tool that can compare two approved files. It can test those guesses.

![A model suggests a comparison, the agent checks policy, a tool returns evidence, and the model assesses whether another step is needed.](diagrams/loop.png)

A typical agent might send the question and column names to a hosted model. The model proposes comparing invoice numbers. The agent checks whether it can run that operation. A tool returns three rows for invoice 1042.

Is that enough? You already know the trap. The model needs the vendor names too. The agent can run another query, add the results to the conversation, and ask the model to interpret them.

That sequence of proposing a step, acting, inspecting the result, and deciding what to do next is an **agentic loop**. The agent may also stop because it reaches a limit, encounters an error, or needs your input.

Two conversations are happening here. The agent may use a provider API to talk to a model in the cloud. It uses ACP to talk to our bridge. An ACP trace can show the file comparison and the answer without revealing every call to the model.

This matters to the finance lead. The files may stay on the server while selected rows travel to a provider for processing. Before using real invoices, check which fields leave the machine, where they go, and what the provider retains.

## 4. Follow the Friday report through the protocol

It’s 9:05. You highlight the total in your browser extension, choose the Friday workspace, and click **Compare files**. The dashboard displays “Connecting.”

On the server, the bridge starts an agent process. We’ll use standard input and output, or *stdio*. The bridge writes to the process’s input and reads from its output. Each message is a UTF-8 JSON object followed by a newline.

A small implementation detail can ruin this first step. If the agent prints “Ready!” to standard output, the bridge may try to parse it as JSON. Keep diagnostics on standard error and drain that stream too. Buffer incoming bytes through a newline, since a single read might contain half a message or several messages at once.

![The client negotiates capabilities, handles authentication if needed, opens a workspace and sends a prompt.](diagrams/setup.png)

ACP uses JSON-RPC 2.0. It gives us three ways to communicate. A **request** has a method and an ID. A **response** matches the ID and carries a result or an error. A **notification** has a method and no ID. It needs no reply.

The examples below show the messages of a representative client and agent. The IDs are invented. We’ll expand the JSON for readability and keep the original one-line format in the trace.

### Can we work together?

The first request goes from the bridge to the agent.

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": 1,
    "clientCapabilities": {}
  }
}
```

The agent answers.

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": 1,
    "agentCapabilities": {
      "loadSession": true
    },
    "authMethods": []
  }
}
```

The two sides have agreed on protocol version 1. A real client should check the response before continuing. If it cannot speak the selected version, it should stop and explain the mismatch.

The capability fields describe different promises. The client offers no optional services here. The agent can still read files using its own tool if the environment permits that. The empty object doesn’t restrict the process’s file access. We’ll give it a workspace with read-only copies.

The agent advertises `loadSession`. Keep that detail in mind for later. It will matter if the server restarts.

Our example assumes an authorized agent and lists no authentication methods. If the agent requires sign-in, use a supported method it advertises and complete the authentication flow. The account that lets you open the dashboard and the account that authorizes the coding agent serve separate purposes.

### Which files are we talking about?

The bridge asks for a new session.

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "session/new",
  "params": {
    "cwd": "/work/friday",
    "mcpServers": []
  }
}
```

The working directory is a path on the team server. The bridge selected it from the projects your account can access. Letting a phone supply an arbitrary server path would defeat that check. The empty list tells the agent we’re supplying no additional MCP servers.

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "sessionId": "s-friday"
  }
}
```

You see “Friday report” in the dashboard. The bridge sees a mapping between your account, investigation 42, the agent connection, and session `s-friday`. That mapping lets a second device find the right conversation after you sign in.

### What exactly did you ask?

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "method": "session/prompt",
  "params": {
    "sessionId": "s-friday",
    "prompt": [
      {
        "type": "text",
        "text": "Explain the $6,000 gap. Leave the files unchanged."
      }
    ]
  }
}
```

This is request 7. It starts a **turn**, the work that follows one prompt. Your instruction to leave the files unchanged is useful guidance. Read-only access enforces that boundary.

The agent sends an update.

```json
{
  "jsonrpc": "2.0",
  "method": "session/update",
  "params": {
    "sessionId": "s-friday",
    "update": {
      "sessionUpdate": "tool_call",
      "toolCallId": "cmp-1",
      "title": "Read register.csv and weekly.csv",
      "kind": "read",
      "status": "pending"
    }
  }
}
```

The dashboard now has enough information to show a pending action. When another update arrives for `cmp-1`, update that card in place. Otherwise one action can appear to run several times.

A useful way to read the trace is to give each identifier a job.

| Identifier | What it tells the bridge |
| --- | --- |
| `s-friday` | Which conversation owns the event |
| `7` | Which prompt is still waiting for its final response |
| `cmp-1` | Which tool card to update |

Now comes the interesting part. The agent has a request of its own.

```json
{
  "jsonrpc": "2.0",
  "id": 91,
  "method": "session/request_permission",
  "params": {
    "sessionId": "s-friday",
    "toolCall": {
      "toolCallId": "cmp-1",
      "title": "Read register.csv and weekly.csv"
    },
    "options": [
      {
        "optionId": "once",
        "name": "Allow once",
        "kind": "allow_once"
      },
      {
        "optionId": "no",
        "name": "Reject",
        "kind": "reject_once"
      }
    ]
  }
}
```

Request 91 travels in the opposite direction. It asks the bridge to collect a decision about tool call `cmp-1`. The phone has enough information to display the actual choices.

Except your phone is silent.

## 5. The spinner that never stops

You open the server logs. There’s the outgoing prompt. There’s the incoming question. Why hasn’t the dashboard changed?

Look at the first version of the client.

```python
send(prompt)
reply = read_until_response(prompt.id)
handle_other_messages()
```

The bridge is waiting for the answer to 7 before handling 91. The agent is waiting for the answer to 91 before finishing 7. Both programs could wait all day.

![Request 91 opens and closes while request 7 is pending. The answer arrives as a notification before the turn ends.](diagrams/turn.png)

Follow the orange arrows. They explain why a client needs to keep reading even while it waits for a response. Both sides can initiate requests.

A dispatcher can sort incoming messages as they arrive. Here’s the idea in pseudocode.

```python
async for message in connection:
    if is_response(message):
        resolve_outgoing_request(message)
    elif is_notification(message):
        enqueue_session_update(message)
    else:
        schedule_incoming_request(message)
```

The last line schedules work and returns control to the reader. A separate handler waits for your decision. If the only reader waits for your finger to hit a button, other sessions sharing that connection can stall too.

There are three details worth testing even if you use an SDK.

- Register the pending request before writing it. A fast agent can answer before your next line runs.
- Track incoming and outgoing requests separately for each connection. The agent could choose 7 for its own request too.
- Serialize writes and preserve the order of events within each session. If a final response overtakes queued text in your UI, the user can see “Done” beside an empty answer.

You fix the dispatcher. Now it can route the question to the phone while it waits for the results.

## 6. Close the laptop

On the next run, it’s 9:06. The meeting is about to start. You close your laptop with the approval dialog still open.

![At 9:05 the browser starts a check. At 9:06 the laptop closes. At 9:08 the phone approves. At 9:15 the dashboard shows the result.](diagrams/handoff.png)

Why does this work? The bridge and the agent are still running on the team server. Your laptop was just one way to reach them. If the laptop hosted both processes and went to sleep, your phone could have a perfectly good internet connection and still receive nothing.

In this design a phone can fetch the investigation with `GET /sessions/42`. A secure WebSocket can carry updates while the screen is open. A push notification can alert you when the app is closed. These are choices for our bridge. Another application can connect if it supports that API and its authentication scheme.

On a private network, a remote phone needs a route to the server, often through a VPN. For public access, place an authenticated HTTPS gateway in front of the service and check project access on every request. Keep provider credentials on the server. Avoid putting financial details in lock-screen alerts.

### Allow once

At 9:08 your phone buzzes. You unlock it. You check the project, the two filenames, and the proposed read. You tap **Allow once**.

The bridge answers the agent.

```json
{
  "jsonrpc": "2.0",
  "id": 91,
  "result": {
    "outcome": {
      "outcome": "selected",
      "optionId": "once"
    }
  }
}
```

The label you tapped was **Allow once**. Its kind was `allow_once`. The agent chose `once` as the identifier for this option. The bridge returns that precise value. Another agent might use a different one.

Only request 91 has finished. Request 7 is still open.

### What if the laptop wakes up?

Suppose the browser reconnects before it receives the updated state. An old dialog is visible, and you click **Reject** to dismiss it. Which answer counts?

![A conditional change accepts the first authorized decision for a pending request. A later attempt sees that the decision is closed.](diagrams/race.png)

Our bridge accepts the first valid answer it records. It checks the signed-in user, the project, the active connection, and the choices the agent offered. Then it tries one conditional database update.

```sql
UPDATE decisions
SET state = 'decided', option_id = :choice
WHERE decision_id = :decision
  AND state = 'pending'
RETURNING decision_id;
```

Here `decision_id` is a unique key the bridge created for this specific request. Only the handler that gets a row back can send the ACP response. The other screen refreshes.

There’s still a gap between recording the choice and delivering it. Imagine the server loses power during that gap. You know what the user chose. You don’t know whether the agent received the answer. That distinction matters even more if the action could change a record.

## 7. The answer arrives before the last message

The comparison tool finishes.

```json
{
  "jsonrpc": "2.0",
  "method": "session/update",
  "params": {
    "sessionId": "s-friday",
    "update": {
      "sessionUpdate": "tool_call_update",
      "toolCallId": "cmp-1",
      "status": "completed"
    }
  }
}
```

The dashboard puts a check mark beside the file read. Then the agent sends a text chunk.

```json
{
  "jsonrpc": "2.0",
  "method": "session/update",
  "params": {
    "sessionId": "s-friday",
    "update": {
      "sessionUpdate": "agent_message_chunk",
      "content": {
        "type": "text",
        "text": "The report counts North invoice 1042 twice, adding $6,000."
      }
    }
  }
}
```

There’s the explanation. In a longer reply, the dashboard would append more chunks in order. Finally the agent sends one last message.

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "result": {
    "stopReason": "end_turn"
  }
}
```

Look for the dollar amount in that last response. It’s gone. The text arrived earlier as a notification. A client that saves only the result of request 7 can prove the turn ended and still lose the entire answer.

At 9:15 you open the dashboard and ask, “What about West’s invoice?” That starts a new turn in the same session. The agent can now help check whether the proposed fix would discard a legitimate bill.

### When can you really resume?

![A disconnected screen, a cancelled turn, an exited process and an uncertain outcome each require different recovery steps.](diagrams/recovery.png)

**The phone loses its connection.** Keep the live session on the server. On reconnect, send the latest view and any missed events. If you use event numbers to track what the phone has seen, those numbers belong to your bridge.

**You press Stop.** The bridge sends a `session/cancel` notification with the session ID. The notification itself has no reply. If cancellation takes effect, the original prompt finishes with a `cancelled` stop reason. Resolve pending permission requests with a cancelled outcome and close the buttons. Stopping a turn cannot undo a completed action.

**The agent process exits.** Reconnect, initialize, and check that `loadSession` capability from the first exchange. When supported, request `session/load` with the saved session ID, working directory, and MCP server configuration. History can arrive as updates before the load response. Rebuild the view without appending duplicates. A replayed tool event is evidence of past work. It grants no permission to repeat it.

**You can’t establish what finished.** Check the actual effect before trying again. For a report, inspect the output. For a payment, consult the payment system. A restored conversation alone can’t settle that question.

## 8. What do we tell finance?

Back in the meeting, the finance lead repeats the question. Can we catch this before the report goes out?

We can give a better answer now. The dashboard helped trace the error. For next Friday, the reporting program needs a repeatable check.

Give the engineer three sample rows. North invoice 1042 appears twice, and West invoice 1042 appears once. Each row is worth $6,000. Counting all three produces $18,000. Keeping one row per invoice number produces $6,000. The expected result is $12,000 under the vendor rule finance confirmed.

That tiny test catches both mistakes. If the vendor and invoice match but the amounts disagree, flag the case for review. A person still has to decide whether a correction was issued.

The engineer can take those three rows and the expected total into the Codex session. Passing along the test explicitly gives the second agent the context it needs and keeps the rest of the finance conversation private.

One dashboard has now helped two people do different jobs. Finance has an explanation it can verify. Engineering has a test it can run before every report. The next time someone asks what ACP contributed, point to the moment your phone buzzed while the original request was still open.

## Next up · Build the bridge

In [Part 3](../03-hands-on/README.md), you’ll build a small Python bridge and a web interface. We’ll start with a simulated agent so you can reproduce the stall without credentials. Then we’ll connect a real coding agent and check which assumptions survive the switch.

Until then, try a small experiment with the [trace](trace.jsonl). Cover the last line. Can you explain the $6,000 gap? Can you prove the turn finished? Now uncover it and hide the line above. Your answers should reverse.

### Protocol references

[ACP overview](https://agentclientprotocol.com/protocol/overview) · [Initialization](https://agentclientprotocol.com/protocol/initialization) · [Session setup](https://agentclientprotocol.com/protocol/session-setup) · [Prompt turns](https://agentclientprotocol.com/protocol/prompt-turn) · [Tool calls](https://agentclientprotocol.com/protocol/tool-calls) · [JSON-RPC 2.0](https://www.jsonrpc.org/specification)

---

[Previous · Part 1](../01-bridge/README.md) | [Next · Part 3 hands-on lab](../03-hands-on/README.md)
