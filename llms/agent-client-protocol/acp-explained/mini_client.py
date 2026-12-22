"""A tiny ACP client: start an agent, open a session, send one prompt.

Usage:  python3 mini_client.py "your prompt" -- <agent command>
e.g.    python3 mini_client.py "Plan the weekend" -- python3 ../03-hands-on/lab/agent.py
        python3 mini_client.py "Summarise README.md" -- kiro-cli acp
Standard library only. Every message is printed, so you can watch the protocol.
"""
import json, os, subprocess, sys

prompt, cmd = sys.argv[1], sys.argv[sys.argv.index("--") + 1:]
agent = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
next_id = 0


def send(msg):
    print("→", json.dumps(msg)[:160])
    agent.stdin.write(json.dumps(msg) + "\n")          # one message per line


def call(method, params):
    """Send a request and handle everything the agent sends until its reply."""
    global next_id
    next_id += 1
    send({"jsonrpc": "2.0", "id": next_id, "method": method, "params": params})
    for line in agent.stdout:
        msg = json.loads(line)
        print("←", line.strip()[:160])
        if msg.get("id") == next_id and "method" not in msg:
            return msg.get("result", msg.get("error"))
        if msg.get("method") == "session/request_permission":   # the agent asks us
            option = msg["params"]["options"][0]["optionId"]      # a real editor asks the user
            send({"jsonrpc": "2.0", "id": msg["id"], "result": {"outcome": {"outcome": "selected", "optionId": option}}})
        elif "id" in msg and "method" in msg:                      # a method we didn't offer
            send({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "Method not found"}})


call("initialize", {"protocolVersion": 1, "clientCapabilities": {},
                    "clientInfo": {"name": "mini-client", "version": "0.1"}})
session = call("session/new", {"cwd": os.getcwd(), "mcpServers": []})["sessionId"]
result = call("session/prompt", {"sessionId": session, "prompt": [{"type": "text", "text": prompt}]})
print("stop reason:", result.get("stopReason"))
agent.stdin.close()
agent.wait(timeout=5)
