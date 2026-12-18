# Your Coding Agent Is Waiting. Can You Answer From Your Phone?

*How to use the Agent Client Protocol to connect Kiro CLI, Codex, or Claude Code to a browser extension, a mobile app, and a web dashboard.*

You’re reading a bug report in your browser. Someone has figured out why customers occasionally get two order confirmations. On a slow connection, the checkout button stays active long enough for a second click.

You highlight the steps to reproduce, open a browser extension, and ask your coding agent to write a failing test. Then you go downstairs for coffee.

A few minutes later, your phone buzzes.

> **Checkout · Kiro CLI**  
> Run `npm test -- checkout` in `storefront`?  
> **Allow once** · **Reject**

You check the command and tap **Allow once**. By the time you’re back at your desk, a web dashboard shows the test result and a small patch ready for review.

Three interfaces. One conversation. And the repository never had to move to your phone.

How would you build that?

## Give the agent one client

The first design that comes to mind is to teach the browser extension how to talk to Kiro CLI. Then you add Codex and Claude Code. By the time you start on the mobile app, you’re solving the same problems again. How do you send a prompt? How do you tell whether an agent is still working? How do you respond when it asks for permission?

The [Agent Client Protocol (ACP)](https://agentclientprotocol.com/) gives applications and coding agents a common vocabulary for those interactions. If you’ve used the Language Server Protocol to get autocomplete in an editor, the idea will feel familiar. An editor can request completions from many language servers. An ACP client can send prompts to many coding agents.

Here’s the design choice that makes the coffee break possible. **Run the ACP client on the machine where the code lives.** Give it a small server that your devices can reach. Together, those two pieces form what I’ll call the bridge.

```mermaid
flowchart TD
  P[Phone app] <--> S
  E[Browser extension] <--> S
  W[Web dashboard] <--> S
  subgraph Host[Development host]
    S[HTTPS and WebSocket server] <--> B[Session router and ACP client]
    B <-->|ACP| K[Kiro CLI]
    B <-->|ACP| C[codex-acp]
    B <-->|ACP| A[claude-agent-acp]
    C <--> X[Codex]
    A <--> Y[Claude Code]
  end
```

*Above the bridge, you design the app API. Below it, the bridge speaks ACP to an agent or adapter.*

The bridge has two jobs. Facing your devices, it authenticates users, accepts requests, and streams updates. Facing the agent, it starts a process, opens a session in the right project, and handles the conversation.

In this design, the apps use HTTPS for requests and a secure WebSocket for live updates. The bridge exchanges JSON-RPC messages with the agent over standard input and output, usually called **stdio**. That means the agent can run as a local process without opening a network port of its own.

## Where Kiro CLI, Codex, and Claude Code fit

There are two ways to get an ACP connection. An agent can speak ACP directly, or an adapter can translate between ACP and the agent’s own interface.

- **Kiro CLI** supports ACP directly. The bridge can launch it with `kiro-cli acp`.
- **Codex** can connect through [codex-acp](https://github.com/zed-industries/codex-acp).
- **Claude Code** can connect through [claude-agent-acp](https://github.com/zed-industries/claude-agent-acp).

An adapter handles the differences specific to one agent. The bridge handles the parts shared by your apps, such as deciding which phone can see a particular session.

That distinction matters when you add a new agent. You can keep the phone’s approval screen and the browser’s prompt box. You’ll still need to check which features the new integration supports, how it authenticates, and what its permission settings allow.

## Follow one prompt through the bridge

Let’s go back to the double-click bug. The extension sends the selected text, the task, and a project identifier to the bridge. The bridge checks your access and looks up the project’s working directory on the development machine.

When it starts the agent, the bridge sends `initialize` to agree on a protocol version and exchange capabilities. After any required authentication, it opens a session with `session/new`. The agent returns a session ID.

Now the bridge can send a message like this.

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "method": "session/prompt",
  "params": {
    "sessionId": "checkout-42",
    "prompt": [
      {
        "type": "text",
        "text": "Reproduce the double-click checkout bug with a failing test, then propose a minimal fix."
      }
    ]
  }
}
```

There are two IDs here. The `id` matches this request to its eventual response. The `sessionId` tells the agent which conversation the prompt belongs to. Your next prompt gets a new request ID and can stay in the same session.

While the prompt is running, the agent can send `session/update` notifications. The bridge might receive a chunk of text, a tool call, or an update to a tool call. The dashboard can show each event as it happens. Your phone can stay quiet until there’s a decision to make.

```mermaid
sequenceDiagram
  participant P as Phone
  participant B as Bridge
  participant A as Agent
  P->>B: Send task
  B->>A: session/prompt
  A-->>B: session/update
  B-->>P: Show progress
  rect rgb(245, 200, 150)
    A->>B: session/request_permission
    B->>P: Show command and options
    P->>B: Allow once
    B->>A: Return selected option
  end
  A-->>B: Prompt result
  B-->>P: Show summary
```

*The phone can also start a task. The orange arrows show a permission request and its response during a single turn.*

If the agent needs approval to run the test, it can send a `session/request_permission` request back to the bridge. That’s the interesting part of this exchange. **The agent can ask the client a question while the client is still waiting for an answer.**

The bridge saves the pending request and alerts your phone. When you open the app, it fetches the command and the options the agent actually offered. If you choose “Allow once,” the bridge returns the corresponding option ID to the agent.

Suppose you also have the dashboard open. What happens if you click “Reject” there a second later? The bridge should accept only the first valid decision, close the request on every device, and show who answered it. That’s a small detail until two screens disagree about whether a command ran.

## Give each screen a different job

The payoff comes when you stop trying to fit a terminal onto every screen.

### A browser extension for capturing context

A useful first feature is a right-click action called **Send selection to agent**. Let the user preview the selected text, choose a project, and add an instruction.

For the checkout bug, the most valuable detail might be buried in a comment halfway down the page.

> I can only reproduce it with network throttling turned on. The second click has to land before the first request finishes.

That sentence tells the agent how to design the test. Sending just the selection also keeps unrelated comments, cookies, and page content out of the request. Treat anything copied from a web page as untrusted input and keep it separate from the user’s instructions.

### A phone app for decisions

On a phone, I’d start with a list of requests waiting for me. Each one should identify the project, agent, working directory, and proposed action. If the command is too long to read safely, I want a way to expand it or defer the decision.

The push notification itself can simply say “Checkout needs your review.” Fetch the details after the app unlocks. That keeps commands and potentially sensitive file paths off the lock screen.

### A web app for reviewing the work

Back at your desk, the most useful view is the evidence. Show the failing test, the proposed diff, and the result of running the same test after the change.

For this bug, I’d look for a test that holds the first request open, clicks twice, and verifies that only one order request went out. Then I’d ask a follow-up.

> If the first request fails, can the customer try again?

Because the dashboard is attached to the same live session, the agent already has the context for that question.

## What happens when the laptop sleeps?

This is the first thing I’d test before relying on the bridge away from home.

If the phone loses its connection, a bridge that keeps the agent running and records recent events can catch the phone up when it reconnects. If the laptop hosting the bridge goes to sleep, the work pauses too. For longer jobs, you may want an always-on development machine with its own checkout and limited credentials.

Recovering after an agent process exits is a separate problem. Check for session-loading support before promising that a conversation can resume. A saved transcript is useful for review, but it can’t bring a running command back to life.

I’d also keep the first version on a private network, authenticate each device, and restrict access to approved workspaces. Give the agent only the credentials it needs. If a permission request expires or the agent cancels it, discard any late approval.

## Start with one interruption

If I were building this over a weekend, I’d pick one agent, one repository, and one mobile-friendly web page. I’d start a task from my laptop, close the browser tab, and see whether I could answer a pending permission request from my phone.

Then I’d reopen the laptop and check that the decision appeared exactly once.

That little experiment tests the most important design choice in the whole system. The bridge owns the live connection to the agent. Each screen can come and go.

Once that works, you can put the conversation wherever it’s useful, right down to the browser tab where you first spotted the bug.

---

[Back to the ACP series](../) · [All LLM series](../../)
