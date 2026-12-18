# Why Is the Report Off by $6,000? A Beginner’s Guide to ACP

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

![You choose the goal. The client sends ACP messages to the agent, which uses a model and tools.](diagrams/roles.png)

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

Here are three messages you might see during the investigation.

- **Progress** — “I’ve checked the dates. Both reports cover the same week.” You can keep working.
- **Permission** — “May I run the comparison test on the sample files?” A decision is pending.
- **Result** — “These two rows account for the difference.” You can check the evidence.

Imagine trying to build those three screens by searching a chat transcript for the word “permission.” Even “No further permission is needed” might trigger a button. A dedicated request gives the app a much more reliable signal.

## Why use a common protocol?

Suppose your team builds a review screen with a list of files, a progress indicator, and a button to stop the task. Then another team asks to use a different coding agent.

Without a shared interface, the developer may need to learn a second way to start a conversation, interpret progress, and handle interruptions. Each new feature has to account for those differences.

With ACP, the developer can reuse the parts of the screen that follow the same rules. When the client and agent first connect, they exchange information about what they support. This is called **capability negotiation**. For example, a client can check whether an agent supports loading an earlier session before offering a “Resume” button.

The agents can still produce different answers. One might compare the totals first. Another might inspect the program that generated the report. The protocol gives the client a consistent way to follow either investigation.

## How the same task reaches your phone

A code editor can start a coding agent directly on your computer. That works well until you close the editor or leave your desk. A phone app needs a way to reach the conversation that’s already in progress.

One solution is a **bridge**. In this design, it’s a small service running on a work computer or a server. It stays connected to the agent while you switch screens.

![Browser, phone, and dashboard connect to a bridge. Its ACP client works with Kiro CLI, Codex, or Claude Code.](diagrams/architecture.png)

Read this picture from the middle out. The bridge has two jobs.

On the **device side**, it checks who you are and which projects you can access. It accepts requests from the apps over HTTPS. It can also send live updates over a secure WebSocket, a connection that stays open while the app is in use.

On the **agent side**, the bridge acts as the ACP client. It starts the selected agent, opens the right workspace, and keeps track of each session. A workspace is the folder containing the files the agent will work with.

The three agents in the diagram are alternatives. For this investigation, you pick one. Here’s how three different screens could take part.

### In the browser, capture the question

You highlight the $54,000 total in the weekly report. A browser extension lets you preview the selection and attach the approved register. You tell it to compare the two files.

A useful extension shows exactly what it will send. There may be salaries, customer names, or private notes elsewhere on the page. One selected total and the right files may be enough.

### On the phone, make a decision

The phone buzzes while you’re walking to the meeting. The alert says “Friday report needs review.” After you unlock the app, it shows the project, the proposed action, and the files involved.

You expected a comparison of two copies. If the request asks to update a live finance system, you have a reason to stop. If you can’t tell what an action will do, leave it for someone who can check.

### On the dashboard, inspect the evidence

A dedicated web app has room for the two reports side by side. You can click a row to see its source, check the arithmetic, and ask a follow-up question in the same session.

This handoff works because the bridge keeps the conversation open. Your phone only needs to reconnect to the bridge. If the computer hosting it goes to sleep, the investigation may pause. A team that needs continuous access could run the bridge on a managed server.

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

A test is a repeatable check with an expected result. Running it first helps establish that the example actually catches the bug.

![Counting all rows gives $18,000. Grouping by invoice alone gives $6,000. Grouping by vendor and invoice gives $12,000.](diagrams/test.png)

The middle result explains why the West invoice belongs in the test. With only North’s two rows, a careless fix that grouped by invoice number alone would pass. West forces the program to distinguish two vendors.

The developer can now ask for a small change and inspect the lines the agent proposes. Before accepting it, I’d add one more case. What if North’s two entries have different amounts? The program should flag a conflict for review. Quietly taking whichever row came first could hide a correction.

### Where Kiro CLI, Codex, and Claude Code fit

A CLI, or command-line interface, lets you work with a program by typing commands. When a bridge runs a coding agent, it needs a predictable way to exchange messages with that program.

- **Kiro CLI** can start in ACP mode with `kiro-cli acp`.
- **Codex** can connect through the [codex-acp adapter](https://github.com/zed-industries/codex-acp).
- **Claude Code** can connect through the [claude-agent-acp adapter](https://github.com/zed-industries/claude-agent-acp).

An adapter translates between ACP and one agent’s interface. The bridge handles the users, devices, and sessions. Each agent still needs its own setup and credentials.

### What one ACP message looks like

You’ve already seen the human version of the task. Here is a simplified version of what the bridge could send after opening a session.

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

Read the last line of text first. That’s the instruction. The rest is an envelope.

The `method` tells the agent what kind of request this is. The `sessionId` identifies the conversation. The number `7` lets the bridge match this request to its reply. A follow-up question gets a new request number and can keep the same session ID.

ACP uses a message format called JSON-RPC. In a local setup, the bridge can send and receive these messages through the agent program’s standard input and output, often called *stdio*. The agent can run without opening its own network port.

While the test runs, the agent can send `session/update` messages. If it needs a decision, it can send `session/request_permission`. The bridge should show the choices the agent actually offered. If you answer on your phone, the dashboard should close that same request. An old notification should never approve a later command.

## What I’d try first

Start with an invented three-row file like the one above. Keep it in a separate folder with no live credentials. Ask the agent to show its calculation, then change one vendor name and see whether it can explain the new total.

If you build the phone connection, try closing the browser halfway through a task. Reopen it after answering a request on the phone. Check that the decision appears once, in the right conversation. Before using real records, restrict access to the approved workspace and check where the agent sends data for processing.

The most useful question in Friday’s meeting might turn out to be “Did we count the invoice twice, or did we pay it twice?”

A person spotted the difference between those questions. The agent helped trace the rows. ACP gave the app a way to show the work and ask for a decision along the way.

---

[Explore the ACP specification](https://agentclientprotocol.com/) · [ACP series](../) · [All LLM articles](../../)
