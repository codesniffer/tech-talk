# LinkedIn Post — ACP Explained

---

Three apps. Three AI agents. Nine custom integrations. Sound familiar?

That's the problem the Agent Client Protocol (ACP) solves — and I wrote a guide that explains it the way a networking textbook explains TCP/IP.

ACP is the LSP for AI agents. Just like the Language Server Protocol let every editor work with every programming language, ACP lets any app — VS Code, IntelliJ, a CLI, a web app — run any AI coding agent through one standard protocol.

The whole thing runs on JSON-RPC over stdin/stdout pipes. 28 methods. Two message types: requests (which expect a reply) and notifications (fire-and-forget). That's the entire foundation.

What surprised me most: I built a working ACP client in 43 lines of Python. No dependencies. It launches an agent, opens a session, sends a prompt, handles streaming updates and permission requests, and prints the result.

Then I built a multi-agent chat app on top of it. You pick Claude Code, Codex, or Kiro CLI from a dropdown, ask the same question, and watch each agent take a completely different approach — different tool calls, different strategies, same protocol. Switch agents mid-project and files carry over because they're on disk. Only chat history resets.

The guide covers the full stack: transport, capability handshake, sessions with a state machine lifecycle, streaming turns, permissions, filesystem and terminal access, MCP integration, remote agents, and extensibility.

If you're building tools that interact with AI agents — or just curious how your editor actually talks to them — this might save you some time.

Full article (12 sections, ~25 min read):
https://github.com/codesniffer/tech-talk/blob/main/llms/agent-client-protocol/acp-explained/README.md

#AgentClientProtocol #ACP #AIAgents #SoftwareEngineering #DeveloperTools
