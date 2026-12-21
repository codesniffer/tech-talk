# LinkedIn post

One post for the whole series. Attach `acp-at-a-glance.png` (in this folder), and replace `[Medium link]` with the Part 1 Medium URL before you post.

---

Every AI coding agent has its own app. Want a second opinion from another agent? You open a different tool and start over.

The Agent Client Protocol (ACP) fixes that. It's an open standard for how an app talks to an AI agent, the way a travel adapter lets one plug fit any socket.

→ Apps: code editors (Zed, JetBrains, VS Code), notes (Obsidian, Jupyter), team chat (Slack, Telegram), phone and web apps, or one you build yourself.

→ Agents: Kiro CLI, Gemini CLI and GitHub Copilot CLI speak ACP natively. Claude Code and Codex join through small adapters.

→ The messages: a handful of JSON-RPC calls. initialize, session/new, session/prompt, then the agent streams updates, asks permission, and says when it's done.

Switch the agent inside the same app and your files carry over. Only the agent's chat memory starts fresh.

I wrote a five-part series that goes from the idea to the messages, a runnable lab with three real agents, using it from a phone, and the design behind it. No agent account needed to try the lab.

📖 Medium: [Medium link]
💻 Code, diagrams and lab: https://github.com/codesniffer/tech-talk

#AIAgents #OpenSource #SoftwareDevelopment
