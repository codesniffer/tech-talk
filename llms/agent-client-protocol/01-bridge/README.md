# Why Is the Report Off by $6,000? A Beginner’s Guide to ACP

**Part 1 of 3** · [Part 1 · The $6,000 discrepancy](../01-bridge/README.md) | [Part 2 · What Really Happens When You Talk to an AI Agent?](../02-protocol/README.md) | [Part 3 · Build your own ACP bridge](../03-hands-on/README.md)

*Start with two reports that disagree. Follow the evidence to a software bug, then see how you could carry the same investigation from your desk to your phone.*

It’s Friday morning. You’re about to present the weekly project update. The finance team’s invoice register says $48,000. Your project report says $54,000.

Someone in the meeting will ask where the extra $6,000 went. What would you check first?

![The weekly report is $6,000 higher than the $48,000 invoice register.](diagrams/gap.png)

You could start by checking the dates. Maybe one report includes Friday and the other stops on Thursday. You could check whether both totals include tax. Or you could look for an invoice that got counted twice.

You ask a colleague to investigate. You’d probably tell them which files to use, what to look for, and when to stop.

> Compare these two reports for the same week. Show me the rows that explain the difference. Leave the originals alone.

Imagine typing that request into a desktop app. You give it access to copies of the two reports. A moment later, the app shows you a progress update. Then a button appears asking you to approve a comparison.

How did the app know when to show a button and when to simply display a sentence?

## What is ACP?

ACP is a shared set of rules for exchanging messages between an application and an AI agent. It was designed for coding agents and the software people use to work with them, such as code editors.

Think about an email that says “Approved.” Which expense did the sender mean? Now imagine clicking **Approve** on an expense claim. The software can attach your decision to that exact claim.

ACP gives software a similar way to keep track of a conversation. To see how it works, let’s meet the two programs involved.

**The agent** investigates the discrepancy. It can use a large language model (LLM) to interpret your question and suggest what to check. It can also use tools to read files and calculate totals. A model can suggest that tax might explain the difference. An agent with the right tools can check the tax column.

**The client** is the software that talks to the agent on your behalf. In our example, the desktop app is the ACP client. A code editor can do the same job.

**The protocol** gives the two programs a shared set of rules. A progress update has one message format. A request for permission has another. The app knows which one it received, even if the agent changes the wording.

![The client talks to the agent over ACP. The agent can call a hosted model through a separate provider API.](diagrams/roles.png)

**Where does the model run?** In the setup above, the agent runs on a computer or server. It might send the column names and your question to a model in the cloud. The model suggests comparing invoice numbers. The agent runs that comparison on the computer and can send the result back for interpretation.

That last connection uses the provider’s own interface. Some setups use a local model instead. Before working with financial records, check what the agent sends off the machine. Even a few rows can contain sensitive information.

### Why use a common protocol?

Suppose your team changes coding tools. You’d still like the same **Allow once** button to work. With ACP, the app can read the options offered by each agent and send back your choice. It doesn’t have to search a chat transcript for the word “permission.” Even “No further permission is needed” could fool that approach.

The client and agent also tell each other which optional features they support. For instance, the app can check whether an agent can load a saved conversation before it offers to reopen one.

For our Friday report, the team has already supplied approved sample files and a comparison tool. ACP provides the communication rules. Your organization still decides which records the agent may see.

## What happens after you press Send?

Here’s how the first minute of the investigation might sound.

> **You** — “Why are we $6,000 over?”  
> **Agent** — “Both reports cover the same dates. May I compare the invoice rows?”  
> **You** — “Allow once.”  
> **Agent** — “Take a look at invoice 1042.”

You can follow that exchange without knowing any technical terms. Three of them become useful when you want to ask a follow-up question.

A **session** is the ongoing conversation about a task. You might call yours “Friday project report.” The software gives it a unique identifier so it can tell your investigation apart from someone else’s.

A **turn** starts when you send a prompt. It can include several steps while the agent works. If you ask a follow-up question after the agent finishes, that starts another turn in the same session.

A **tool call** is an attempt to use a particular capability. Reading the register and comparing the amounts could be two tool calls in a single turn.

![One turn includes a task, a progress update, a permission question, an answer, and a result.](diagrams/approval.png)

Notice who asks the second question. The agent needs a decision from you while it’s still working on your original request. The app can show an approval button and return your choice for that particular comparison.

Let’s open the rows it found.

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

### What does an ACP conversation look like?

Imagine looking over the developer’s shoulder as they run that test in a code editor. The editor is the ACP client.

> **You** — “Run the three-row test. Expect $12,000.”  
> **Agent** — “The test failed. I expected $12,000 and got $18,000.”  
> **Editor** — “Turn complete.”

How can the editor say “complete” when the test failed? Let’s look at the three messages behind those lines. ACP uses a format called JSON-RPC to tell them apart.

**1. The ACP client sends your request.**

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

The session ID keeps the question in the developer’s conversation about the report. The number `7` identifies this particular request. Watch where it appears again.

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

The editor can display the result immediately. A longer answer might arrive in several pieces. Each piece is called a *chunk*.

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

There’s `7` again. The editor can now stop the spinner for that request. The agent finished its turn, and the test caught the $6,000 error. That’s exactly what the developer wanted to see before changing the code.

## How the same task reaches your phone

The developer fixes the bug. The three-row test passes. Now it’s time to check a full week of sample reports.

The developer starts the check and walks into a meeting. Five minutes later, the agent needs permission to read another file. The question is sitting on a screen back at the desk.

Could the developer answer from a phone? And could someone who started a check in a browser open the same investigation on a different device?

### Introducing the optional bridge

So far, the desktop app has spoken directly to the agent. For the next run, let’s move that responsibility into a service on the team server. We’ll call it a **bridge**.

The bridge runs the ACP client and keeps the conversation open. It also gives the phone, browser extension, and web dashboard a way to reach that conversation.

![At a desk, the desktop app is the ACP client. Across devices, the server bridge is the ACP client and the screens use its app API.](diagrams/compare.png)

Look at the bottom of both columns. The connection between the ACP client and the agent stays the same. What changes is where the client runs. **You can use ACP without a bridge.** We added one because we want to switch screens.

### One investigation across three screens

**At your desk**, you use a browser extension to select the weekly report. You preview what you’re sharing, choose the approved workspace, and start the check through the bridge.

**On your phone**, you sign in and open “Friday report.” The agent wants to read the second import. You check the filename and approve that one action. A request to change a live finance record would be a good reason to stop.

**Back in the browser**, you open the same investigation. The dashboard shows that North’s invoice was counted once. You ask, “Did we keep West’s invoice too?” The agent can use the context from the earlier comparison.

### Where Kiro CLI, Codex, and Claude Code fit

A command-line interface (CLI) lets a developer run a program by typing commands. A team can make several of these tools available from one dashboard. Each row below opens its own conversation.

| Investigation | Agent | Status |
| --- | --- | --- |
| Friday report | Kiro CLI | Checking vendor totals |
| Import tests | Codex CLI | Waiting for review |
| Release notes | Claude Code | Draft ready |

![An extension, phone, and web app reach the server’s bridge over HTTPS. The bridge uses ACP with Kiro CLI, Codex, or Claude Code. The agents can contact cloud providers.](diagrams/architecture.png)

Read the diagram from the top. The apps use the bridge’s web interface, often called an API. The bridge checks who you are and routes your request to the right agent. That’s where ACP comes in. The agent may then contact its model provider over a separate connection.

Some agents speak ACP directly. Others use an **adapter**, a small program that translates between ACP and the agent’s own interface.

- **Kiro CLI** can start in ACP mode with `kiro-cli acp`.
- **Codex** can connect through the [codex-acp adapter](https://github.com/zed-industries/codex-acp).
- **Claude Code** can connect through the [claude-agent-acp adapter](https://github.com/zed-industries/claude-agent-acp).

An app that wants to join this dashboard needs to support the bridge’s API and sign-in method. The bridge keeps the sessions separate. Opening the Codex row won’t automatically give Codex the conversation you had with Kiro.

### Where can the bridge run?

A desktop works for an experiment while it stays awake. A team can also use a private server reachable over the company network or VPN. A cloud server can support remote access through a secure sign-in page with project permissions. In each case, the agent needs a place to keep running.

### What does resume really mean?

If you close the browser while the server keeps working, you can reconnect to the same live investigation. Start the job through the bridge if you want that handoff. Installing a bridge later won’t automatically pick up a job in an unrelated terminal.

If the agent itself stops, recovery depends on what it saved and what it can reload. Before repeating a command, check what actually finished.

## A quick reference

| Term | What it means in the Friday report |
| --- | --- |
| LLM | The model that suggests what to check |
| Agent | The program that uses the model and tools to investigate |
| Tool | A capability such as comparing two files |
| ACP | The rules for messages between client and agent |
| ACP client | The program that sends your question and handles replies |
| Bridge | An optional service that lets several devices reach the ACP client |
| Adapter | A translator for an agent that needs help speaking ACP |
| Session | The ongoing conversation about the report |

## What I’d try first

Start with an invented three-row file like the one above. Keep it in a separate folder with no live credentials. Ask the agent to show its calculation.

Try changing the vendor on the second North row to a third vendor. If all three invoices are now valid, the expected total rises to $18,000. Ask the agent to explain why. You’ve changed one detail and given yourself a way to check the answer.

Before working with real records, restrict access to the approved workspace and check where the agent sends data for processing.

The most useful question in Friday’s meeting might turn out to be “Did we count the invoice twice, or did we pay it twice?”

A person spotted the difference between those questions. The agent helped trace the rows. ACP gave the app a way to show the work and ask for a decision along the way.

In [Part 2](../02-protocol/README.md), we’ll follow one permission request through the bridge and find out how two perfectly healthy programs can end up waiting for each other.

---

[Explore the ACP specification](https://agentclientprotocol.com/) · [ACP series](../) · [All LLM articles](../../)

[Continue to Part 2 · What Really Happens When You Talk to an AI Agent?](../02-protocol/README.md)
