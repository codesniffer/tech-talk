# Why Is the Report Off by $6,000? A Beginner’s Guide to ACP

**Part 1 of 3** · [Part 1 · The $6,000 discrepancy](../01-bridge/README.md) | [Part 2 · What Really Happens When You Talk to an AI Agent?](../02-protocol/README.md) | [Part 3 · Lab outline](../03-hands-on/lab/README.md)

*Follow one question from a browser to a phone to a developer’s desk. Along the way, learn how the Agent Client Protocol lets an app work with an AI agent.*

It’s Friday morning. You’re about to present the weekly project update. The finance team’s invoice register says $48,000. Your project report says $54,000.

Someone in the meeting will ask where the extra $6,000 went. What would you check first?

![The weekly report is $6,000 higher than the $48,000 invoice register.](diagrams/gap.png)

You could start by checking the dates. Maybe one report includes Friday and the other stops on Thursday. You could check whether both totals include tax. Or you could look for an invoice that got counted twice.

You ask a colleague to investigate. You’d probably tell them which files to use, what to look for, and when to stop.

> Compare these two reports for the same week. Show me the rows that explain the difference. Leave the originals alone.

Now imagine giving those instructions to an AI assistant through a button in your reporting app. While you get ready for the meeting, you can see which files it has checked. If it needs permission to do something new, it can ask. When it finishes, you can inspect the rows yourself.

How does the app know the difference between “I’m reading a file,” “I need your permission,” and “Here’s what I found”?

That distinction is the reason to learn about the **Agent Client Protocol**, or **ACP**.

## What is ACP?

ACP is a shared set of rules for exchanging messages between an application and an AI agent. It was designed for coding agents and the software people use to work with them, such as code editors.

Let’s unpack the name using the report.

**The agent** is software that can take a goal and work through several steps. It might use a large language model (LLM) to interpret your question and decide what to try next. It can then use tools, such as a file reader or a calculator, to gather evidence. Which tools it has depends on how someone set it up.

**The client** is the software that speaks to the agent on your behalf. It sends your question, receives updates, and gives you a way to respond. In a code editor, the editor can be the client. Later, we’ll put that job on a computer that several devices can reach.

**The protocol** describes how the two sides communicate. It gives each kind of message a name and defines what information belongs in it. A request for permission, for example, can include the action the agent wants to take and the choices available to you.

![The client talks to the agent over ACP. The agent can call a hosted model through a separate provider API.](diagrams/roles.png)

**Where does the model run?** In the setup above, the agent runs on a computer or server. It might send the column names and your question to a model in the cloud. The model suggests comparing invoice numbers. The agent runs that comparison on the computer and can send the result back for interpretation.

That last connection uses the provider’s own interface. Some setups use a local model instead. Before working with financial records, check what the agent sends off the machine. Even a few rows can contain sensitive information.

Think about the difference between an email that says “Approved” and clicking **Approve** on a particular expense claim. The button connects your decision to a specific claim. Everyone can tell which expense you meant.

An ACP client can do something similar. When the agent asks to run a test, the client can return your answer for that specific request. You can still ask questions in everyday language. The structured messages let the software keep track of what each answer means.

There’s an important limit here. ACP has no accounting rules. It doesn’t know whether the register is authoritative, and it doesn’t give an agent access to your company’s records. In our example, a team has supplied approved copies of two files and a tool that can read them. The reporting app and the mobile features are a design we’ll explore.

## What happens after you press Send?

A conversation with an agent has a little more structure than a chat window suggests. Three ideas help explain it.

A **session** is the ongoing conversation about a task. You might call yours “Friday project report.” The software gives it a unique identifier so it can tell your investigation apart from someone else’s.

A **turn** starts when you send a prompt. It can include several steps while the agent works. If you ask a follow-up question after the agent finishes, that starts another turn in the same session.

A **tool call** is an attempt to use a particular capability. Reading the register and comparing the amounts could be two tool calls in a single turn.

![One turn includes a task, a progress update, a permission question, an answer, and a result.](diagrams/approval.png)

Read the arrows from top to bottom. The first one goes from the client to the agent. Halfway down, the direction changes. The agent has a question for you, even though it’s still working on your original request.

Imagine trying to decide when to show an approval button by searching a chat transcript for the word “permission.” Even “No further permission is needed” might trigger a button. A dedicated request gives the app a much more reliable signal.

## Why use a common protocol?

A team can build one review screen for several agents. When the client and agent first connect, they exchange information about what they support. This is called **capability negotiation**. For example, a client can check whether an agent supports loading an earlier session before offering a “Resume” button.

## How the same task reaches your phone

Imagine your team has a web dashboard called **My investigations**. Behind it, a team server runs three coding tools. Each can work with files and run commands. A command-line interface (CLI) is the way you’d normally give one of these tools instructions by typing in a terminal.

On Friday morning, you sign in and see three jobs you’re allowed to view.

| Investigation | Agent | Status |
| --- | --- | --- |
| Friday report | Kiro CLI | Comparing files |
| Import tests | Codex CLI | Waiting for review |
| Release notes | Claude Code | Draft ready |

Each row opens a separate conversation. You can check the release notes without interrupting the comparison. The app remembers which agent and project belong to each row.

### Leave your desk without losing your place

**At your desk**, you select the $54,000 total in a browser extension. You preview the selection, attach the approved copies of the reports, and choose Kiro CLI. The dashboard opens a session called “Friday report.” The agent starts checking the dates. You close your laptop and head to the meeting.

**On your phone**, you open the same dashboard. The dates match. Kiro now wants permission to run a comparison on the two copies. You check the files and the proposed command, then choose “Allow once.” If it had asked to change the live register, you’d have stopped there.

**Back in the browser**, you open “Friday report” and see the rows the agent flagged. You ask, “Do any other vendors use that invoice number?” You don’t have to upload the reports again.

What kept the investigation alive while your laptop was closed?

### The bridge stays on the server

An **ACP bridge** is a service that connects your apps to the agents. In this example, it runs on the team server alongside the tools and the project files. The server keeps working even when every screen is disconnected.

![An extension, phone, and web app reach the server’s bridge over HTTPS. The bridge uses ACP with Kiro CLI, Codex, or Claude Code. The agents can contact cloud providers.](diagrams/architecture.png)

Follow the Friday report down the diagram. Each connection has a different job.

1. **App to bridge.** The phone asks for the latest update over HTTPS. The bridge checks your identity and access to this project.
2. **Bridge to agent.** The bridge acts as the ACP client. It routes your follow-up to the Kiro session in the folder containing the reports.
3. **Agent to cloud.** Depending on its configuration, the agent can call a hosted service. Examples include Kiro’s service, OpenAI for Codex, and Anthropic for Claude Code.

### Which apps can connect?

A team could give its bridge a REST API, a set of web addresses that apps use to request information or submit work. Here’s a small example.

| What you do | What the app sends |
| --- | --- |
| Open the dashboard | `GET /sessions` |
| Check the Friday report | `GET /sessions/42` |
| Ask a follow-up | `POST /sessions/42/messages` |

Here, `42` identifies the Friday report inside the bridge. The bridge maps it to the agent’s session. A phone app, browser extension, or project management tool can connect if it supports this API and signs in successfully. These example addresses are specific to our bridge. ACP defines the messages on the agent side.

### Where can the bridge run?

- **On your desktop.** This is convenient for a first experiment. If that desktop sleeps, the work can pause.
- **On a private server.** A bridge on a private IP address can serve your office network. Away from the office, your phone needs a route in, such as the company VPN.
- **On a cloud or web server.** Choose a host that can keep the bridge and agent processes running. For public access, put an authenticated HTTPS gateway on a public address. The bridge can stay on a private network behind it. Check access on every request and keep agent credentials on the server.

### What does resume really mean?

Closing a browser is easy to recover from when the bridge keeps the agent alive and records updates. Reopening the same row reconnects you to that work.

If the server restarts, the agent may have exited. To restore a saved conversation, the bridge needs its session details and an agent that supports loading it. Check the last completed step before rerunning anything. A saved conversation can’t tell you by itself whether an interrupted command finished.

There’s one more limit. If you started a job yesterday in an unrelated terminal, installing a bridge today won’t automatically bring it into the dashboard. For the handoff above, start the job through the bridge. Switching from Kiro to Codex would also start a separate conversation unless you deliberately pass along context.

## Which invoice belongs in the report?

The agent finds three entries worth checking. Here’s a small sample from the weekly report. Batch A and Batch B are two separate file imports.

![North invoice 1042 appears in both imports. West also issued an invoice numbered 1042. Each invoice is for $6,000.](diagrams/rows.png)

What would happen if you removed every repeated invoice number?

You’d keep one row and lose two. That would erase a valid invoice from West. Two vendors happened to use the same number, and both charged $6,000.

The finance team confirms that, for this register, each vendor uses an invoice number only once. The team checks the original documents and verifies that North submitted one invoice. Both imports included it.

The pair **vendor + invoice number** identifies a bill in this example. Engineers call that combination a *business key*. Other systems may also need a year, a legal entity, or a line number.

Here’s the arithmetic. The three rows contribute $18,000 to the weekly report. The two valid bills total $12,000. The other rows contribute $36,000. Add that to $12,000 and you get the register’s $48,000.

Now you can give a precise answer in the meeting.

> The report counted North’s invoice twice. That explains the $6,000 gap. We still need to check whether any payment was made twice.

That last sentence matters. A reporting error and a duplicate payment leave different evidence. To answer the payment question, someone would need to check the payment records.

## What changes in other fields?

Try replacing the word “invoice” with “reading” or “task.” The question behind the investigation stays useful. **When do two rows describe the same real-world event?**

### Weather and flood monitoring

A river gauge reports 2.4 metres at 08:00 and again at 08:15. A program that removes repeated values would throw away a valid observation. A flat water level can be useful information.

Now suppose two files contain a reading from the same station for 08:00. One shows 2.4 metres and the other 2.6. Was there a correction? Did the files use different time zones? Which version passed quality checks?

An analyst could ask an agent to list the conflicting records with their station IDs, timestamps, units, and revision flags. The analyst can then consult the source feed. Decisions about flood warnings belong with the responsible authorities and their established procedures.

### Project management

A project manager sees 14 overdue tasks in a portfolio report and 11 on the team board. Three tasks appear under two milestones each.

If the meeting is about workload, count the 11 distinct task IDs. If the meeting is about which milestones are at risk, keep all 14 links. Both views can be useful. A good follow-up question is “Show me which milestones depend on the same task.”

In each field, the person doing the work supplies the meaning of the records. The software can help gather evidence and show how the answer changes when you apply a different rule.

## How an engineer would fix the bug

Back at the desk, a developer opens the program that builds the weekly report. It reads every row from each import and adds the amounts. When an invoice appears in two batches, the program counts it twice.

The developer gives the coding agent a smaller version of the problem.

> Use the three sample rows. Write a test that expects $12,000. Run it against the current code before making changes. Show me the failure.

A test is a repeatable check with an expected result.

![Counting all rows gives $18,000. Grouping by invoice alone gives $6,000. Grouping by vendor and invoice gives $12,000.](diagrams/test.png)

The middle result explains why the West invoice belongs in the test. With only North’s two rows, a careless fix that grouped by invoice number alone would pass. West forces the program to distinguish two vendors.

The developer can now ask for a small change and inspect the lines the agent proposes. Before accepting it, I’d add one more case. What if North’s two entries have different amounts? The program should flag a conflict for review. Quietly taking whichever row came first could hide a correction.

### Where Kiro CLI, Codex, and Claude Code fit

How does the dashboard speak ACP to three different tools?

- **Kiro CLI** can start in ACP mode with `kiro-cli acp`.
- **Codex** can connect through the [codex-acp adapter](https://github.com/zed-industries/codex-acp).
- **Claude Code** can connect through the [claude-agent-acp adapter](https://github.com/zed-industries/claude-agent-acp).

An adapter translates between ACP and one agent’s interface. Each agent still needs its own setup and credentials.

### What one ACP message looks like

Imagine watching the developer run the three-row test before fixing the bug. Here’s what you might see on screen.

> **You** — “Run the three-row test. Expect $12,000.”  
> **Agent** — “The test failed. I expected $12,000 and got $18,000.”  
> **Dashboard** — “Turn complete.”

How can the dashboard say “complete” when the test failed? Let’s look at the three messages behind those lines. ACP uses a format called JSON-RPC to tell them apart.

**1. The bridge sends your request.**

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "method": "session/prompt",
  "params": {
    "sessionId": "weekly-report",
    "prompt": [
      {
        "type": "text",
        "text": "Run the three-row test. Expect $12,000."
      }
    ]
  }
}
```

The session ID keeps the question in the Friday report conversation. The number `7` identifies this particular request. Watch where it appears again.

**2. The agent sends the answer as an update.**

```json
{
  "jsonrpc": "2.0",
  "method": "session/update",
  "params": {
    "sessionId": "weekly-report",
    "update": {
      "sessionUpdate": "agent_message_chunk",
      "content": {
        "type": "text",
        "text": "The test failed. I expected $12,000 and got $18,000."
      }
    }
  }
}
```

The dashboard can display the result immediately. A longer answer might arrive in several pieces. Each piece is called a *chunk*.

**3. The agent sends the final response.**

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "result": {
    "stopReason": "end_turn"
  }
}
```

There’s `7` again. The bridge can now stop the spinner for that request. The agent finished its turn, and the test caught the $6,000 error. That’s exactly what the developer wanted to see before changing the code.

What if the agent needs permission to run the test? In [Part 2](../02-protocol/README.md), we’ll see how it can ask you a question while you’re still waiting for an answer.

## What I’d try first

Start with an invented three-row file like the one above. Keep it in a separate folder with no live credentials. Ask the agent to show its calculation, then change one vendor name and see whether it can explain the new total.

If you build the phone connection, try closing the browser halfway through a task. Reopen it after answering a request on the phone. Check that the decision appears once, in the right conversation. Before using real records, restrict access to the approved workspace and check where the agent sends data for processing.

The most useful question in Friday’s meeting might turn out to be “Did we count the invoice twice, or did we pay it twice?”

A person spotted the difference between those questions. The agent helped trace the rows. ACP gave the app a way to show the work and ask for a decision along the way.

---

[Explore the ACP specification](https://agentclientprotocol.com/) · [ACP series](../) · [All LLM articles](../../)

[Continue to Part 2 · What Really Happens When You Talk to an AI Agent?](../02-protocol/README.md)
