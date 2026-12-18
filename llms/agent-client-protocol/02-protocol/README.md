# Inside ACP: Why Your Agent Is Waiting While Your App Is Waiting Too

**Part 2 of 3 · Protocol deep dive**

[Part 1 · The $6,000 discrepancy](../01-bridge/README.md)  |  [Series index](../README.md)  |  [Part 3 · Lab outline](../03-hands-on/lab/README.md)

You tap **Compare invoices**. A spinner appears. On the server, the agent has already found the two files and asked for permission to read them. Your phone never shows the question.

You check the logs. The connection is healthy. Both programs are running. Neither is doing any work.

The bug fits in three lines.

```python
send(prompt)
reply = read_until_response(prompt.id)
handle_other_messages()
```

That last line may never run. The agent needs an answer before it can finish the prompt. Your client has postponed handling the question until the prompt finishes.

In [Part 1](../01-bridge/README.md), we followed a $6,000 discrepancy from a browser to a phone. This time we’ll sit between the client and the agent and watch the messages cross. By the end, you should be able to spot the bug in a trace, design a client that avoids it, and explain what happens when the phone disconnects.

## A request can come from either end

The Agent Client Protocol (ACP) uses JSON-RPC 2.0. Think of each message as one of three shapes.

| Message | Fields to look for | What the receiver does |
| --- | --- | --- |
| Request | `method` and `id` | Returns a result or an error with that ID |
| Notification | `method` without an ID | Processes the event without sending a reply |
| Response | `id` and either `result` or `error` | Completes a request it sent earlier |

In our design the bridge is the ACP client. It launches the agent on the team server. The phone talks to the bridge through the app’s own API. The agent can separately contact a model provider.

The word *client* can be misleading here. It describes a role in the conversation. **Both sides can send requests.** Watch what happens to request 7 while request 91 is open.

![The client opens request 7. The agent opens request 91 in the opposite direction. The client answers 91 before the agent can finish 7.](diagrams/turn.png)

The orange exchange is the part our three-line program missed. The green arrows are notifications. No one owes them a reply.

## Start with the connection

We’ll use ACP over standard input and output, commonly called *stdio*. The client writes to the agent’s input and reads the agent’s output. Each message is one UTF-8 JSON object followed by a newline. The examples below are expanded for reading. The [complete example trace](trace.jsonl) has one message per line in conversation order, combining both directions.

Two details matter when you implement this.

- A single read may give you half a message or several at once. Buffer through a newline before parsing.
- Reserve standard output for protocol messages. A debug line like “Starting agent…” on that stream can break a perfectly good parser. Send diagnostics to standard error and drain that stream too.

### Agree on capabilities

The client starts with `initialize`. Here it offers protocol version 1 and advertises no optional client services.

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

The agent replies.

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

An empty `clientCapabilities` matters. The agent cannot count on the client providing a file-reading service. In this example the agent has its own tool that reads a pair of sample files. Restrict that tool’s access through the host environment. A capability declaration alone cannot confine a process.

The other direction matters too. This agent advertises `loadSession`, so the client can offer to load a previous session. Another implementation may omit that feature. Check the negotiated version and capabilities before enabling controls.

This example assumes the agent is already authorized. If authentication is required, follow the agent’s advertised methods and complete the appropriate authentication flow. Signing in to the dashboard and authorizing the agent with its provider are separate steps.

### Open the workspace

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

The working directory is an absolute path on the server. The empty array means we’re supplying no additional Model Context Protocol (MCP) servers. ACP handles the client–agent conversation. MCP is one way an agent can reach external tools or data.

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "sessionId": "s-friday"
  }
}
```

The agent assigned `s-friday`. Keep it as an opaque value. Your mobile API might call this investigation `42`. The bridge has to map that number to the right user, agent connection, and ACP session.

## Follow one turn

The client sends the prompt that started our investigation.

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

The agent announces a tool call. We’ll use a synthetic read-only comparison tool.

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

At this point there are three identifiers on the screen. Each answers a different question.

| Value | Question |
| --- | --- |
| `s-friday` | Which conversation should display this event? |
| `7` | Which outstanding request will the final response complete? |
| `cmp-1` | Which tool card should change when progress arrives? |

If the client adds a new card for every update, the user may see the same comparison several times. Keep one card per session and tool call. Apply updates to that card and retain fields the update leaves out.

### The agent asks a question

Here comes a fourth identifier, `91`. It belongs to a request initiated by the agent.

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

The client can now show the user a real choice. It should present the action and the options the agent supplied. In a production app, include the workspace and enough detail to judge the action. If the user taps **Allow once**, return the option’s identifier.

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

Three values here are easy to confuse. The label `Allow once` is for the person. The kind `allow_once` tells the client what the choice means. The value `once` is the agent’s identifier for that specific choice. Another agent could choose a different identifier.

The original prompt is still pending. We’ve answered only request 91.

### The agent finishes the work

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

The tool card can now show a check mark. The agent still has to explain what it found. In this short example it sends one text chunk.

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

Finally, the agent returns a response for request 7.

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "result": {
    "stopReason": "end_turn"
  }
}
```

Notice what’s missing from that last message. The dollar amount arrived earlier, in a notification. A client that only saves the final response will remember that the turn ended and lose the answer.

A completed tool, an ended turn, and a verified financial conclusion are three different milestones. The duplicate row explains the extra $6,000 in the report. Whether the vendor received two payments requires separate records.

## Fix the stalled client

The fix is to keep reading while a decision is pending. Here’s the shape of a dispatcher in pseudocode.

```python
async for message in connection:
    if is_response(message):
        resolve_outgoing_request(message)
    elif is_notification(message):
        enqueue_session_update(message)
    else:
        schedule_incoming_request(message)
```

The important line is the last one. It schedules work and promptly gives control back to the reader. A separate handler can wait for the phone. An `await` inside the only read loop would recreate the original problem if it blocked that loop until a user answered.

A practical implementation needs three safeguards.

1. **Register before sending.** Create the pending entry for request 7 before writing its bytes. A fast response can otherwise arrive before there’s anything to resolve.
2. **Separate directions.** Keep outgoing requests and incoming decisions in different maps scoped to the connection. The agent could also choose 7 for a request of its own. The two directions have independent ID spaces.
3. **Preserve order.** Serialize writes so two replies cannot interleave their bytes. Process each session’s events in order, and drain earlier updates before marking the turn complete in the UI.

## What if both screens answer?

You approve the comparison on your phone. A browser tab that was asleep wakes up and still shows **Reject**. Someone clicks it.

![The bridge accepts the first valid decision and tells the second screen the request has already been decided.](diagrams/race.png)

Our bridge uses a simple policy. The first authorized decision that reaches a still-pending request wins. The bridge checks the user, the connection, the session, and the offered choice. Then it performs one conditional change.

```sql
UPDATE decisions
SET state = 'decided', option_id = :choice
WHERE decision_id = :decision
  AND state = 'pending'
RETURNING decision_id;
```

This example assumes the bridge created a unique decision record and validated access before the update. Only the handler that gets a row back can send the ACP response. The other screen refreshes its view.

There’s still a failure window. The bridge could crash after saving the decision but before the agent receives it. The database tells us what the user chose. It cannot prove the agent ran the tool. Show the outcome as uncertain until you can reconcile it. Never replay an old approval into a new connection just because the request numbers match.

## Stop, reconnect, or recover?

These actions look similar from a phone. They produce different messages on the server.

**Stop the turn.** The client sends a `session/cancel` notification with the session ID. There’s no separate response to that notification. If cancellation takes effect, expect the original prompt to finish with `stopReason` set to `cancelled`. Resolve outstanding permission requests with a cancelled outcome. A cancellation cannot undo an external action that already happened.

**Reconnect a screen.** If only the phone disconnected, the bridge may still have an active agent. Return the latest snapshot and replay any missed updates from the bridge’s own event log. An event cursor for this purpose belongs to the app API.

**Recover after a restart.** Reinitialize the connection and check for `loadSession`. If supported, use `session/load` with the saved session ID, working directory, and MCP server configuration. The agent can replay history through updates before it answers the load request. Rebuild the view without duplicating text already on the screen. A historical tool event is never permission to run that tool again.

## A quick test for your next integration

Hide the last line of the [trace](trace.jsonl). Can the UI show the $6,000 explanation? Yes. Can it mark request 7 as finished? No.

Now hide the text notification and put the final line back. The client knows the turn ended, yet has no explanation to show. That’s the failure a test that checks only the final status would miss.

In Part 3 we’ll use this same trace to reproduce the stalled client, repair the dispatcher, and race two decisions against one pending request.

### References

- [ACP protocol overview](https://agentclientprotocol.com/protocol/overview)
- [Initialization](https://agentclientprotocol.com/protocol/initialization) and [session setup](https://agentclientprotocol.com/protocol/session-setup)
- [Prompt turns](https://agentclientprotocol.com/protocol/prompt-turn) and [tool calls](https://agentclientprotocol.com/protocol/tool-calls)
- [JSON-RPC 2.0 specification](https://www.jsonrpc.org/specification)

---

[Previous · Part 1](../01-bridge/README.md) | [Next · Part 3 lab outline](../03-hands-on/lab/README.md)
