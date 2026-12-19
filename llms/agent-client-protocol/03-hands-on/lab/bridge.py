"""One local user, one live session, many screens. Python 3.11+."""
import argparse
import asyncio
import json
from pathlib import Path
import secrets
import shutil
import sys
import tempfile

from aiohttp import web

HERE = Path(__file__).resolve().parent
PROMPT = ("Compare weekly.csv and register.csv by vendor and invoice. Report totals, "
          "duplicates and conflicting amounts. Leave files unchanged.")
COMMANDS = {"sim": [sys.executable, str(HERE / "agent.py")],
            "kiro": ["kiro-cli", "acp"], "codex": ["codex-acp"],
            "claude": ["claude-agent-acp"]}


class Bridge:
    def __init__(self, mode="sim", stall=False):
        self.mode, self.stall = mode, stall
        self.token = secrets.token_urlsafe(32)
        self.state = dict(mode=mode, status="Connecting", text="", events=[], decisions={}, tools={})
        self.pending = {}
        self.screens = set()
        self.next_id = 7
        self.turn = None
        self.session = None
        self.timer = None

    def publish(self):
        # Each subscriber only needs the latest complete snapshot.
        for queue in self.screens:
            if queue.empty():
                queue.put_nowait(True)

    def send(self, **fields):
        data = json.dumps({"jsonrpc": "2.0", **fields})
        self.proc.stdin.write((data + "\n").encode())
        self.log("→", fields)

    def log(self, direction, msg):
        label = msg.get("method", "error" if "error" in msg else "response")
        if label == "session/update":
            label += " · " + msg["params"]["update"]["sessionUpdate"]
        ident = f" #{msg['id']}" if "id" in msg else ""
        events = self.state["events"]
        events.append(direction + " " + label + ident)
        del events[:-60]
        self.publish()

    async def call(self, ident, method, **params):
        future = asyncio.get_running_loop().create_future()
        self.pending[ident] = future
        try:
            self.send(id=ident, method=method, params=params)
            return await asyncio.wait_for(future, 60)
        finally:
            self.pending.pop(ident, None)

    async def start(self, cwd):
        self.proc = await asyncio.create_subprocess_exec(
            *COMMANDS[self.mode], cwd=cwd, stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, limit=4*1024*1024)
        self.reader = asyncio.create_task(self.read())
        hello = await self.call(1, "initialize", protocolVersion=1, clientCapabilities={})
        if hello["protocolVersion"] != 1:
            raise RuntimeError("Requires ACP v1")
        session = await self.call(2, "session/new", cwd=str(cwd), mcpServers=[])
        self.session = session["sessionId"]
        self.state["status"] = "Ready"
        self.publish()

    async def close(self):
        if self.timer:
            self.timer.cancel()
        if hasattr(self, "proc"):
            if self.proc.returncode is None:
                self.proc.terminate()
                try:
                    await asyncio.wait_for(self.proc.wait(), 3)
                except TimeoutError:
                    self.proc.kill()
                    await self.proc.wait()
            self.reader.cancel()
            await asyncio.gather(self.reader, return_exceptions=True)

    async def read(self):
        try:
            async for line in self.proc.stdout:
                msg = json.loads(line)
                self.log("←", msg)
                self.dispatch(msg)
        finally:
            for future in self.pending.values():
                if not future.done():
                    future.set_exception(RuntimeError("Agent disconnected"))
            self.state["decisions"].clear()
            self.state["status"] = "Disconnected · restart bridge"
            self.turn = None
            self.publish()

    def dispatch(self, msg):
        ident, method, params = msg.get("id"), msg.get("method"), msg.get("params", {})
        if method is None:
            future = self.pending.get(ident)
            if future and not future.done():
                if "error" in msg:
                    future.set_exception(RuntimeError(msg["error"]["message"]))
                else:
                    future.set_result(msg["result"])
            elif self.turn is not None and ident == self.turn:
                self.turn = None
                self.state["decisions"].clear()
                self.state["status"] = msg.get("result", {}).get("stopReason", "Prompt failed")
                if self.timer:
                    self.timer.cancel()
            return
        active = (self.turn is not None and params.get("sessionId") == self.session
                  and self.state["status"] != "Cancelling")
        if method == "session/request_permission":
            if not active:
                self.send(id=ident, result={"outcome": {"outcome": "cancelled"}})
            elif self.stall:
                self.state["decisions"].clear()
                self.stalled_id = ident
                self.state["status"] = "Stalled · ignoring permission for 4 seconds"
                self.timer = asyncio.get_running_loop().call_later(4, self.cancel)
            else:
                key = secrets.token_urlsafe(16)
                self.state["decisions"][key] = dict(id=ident, tool=params["toolCall"],
                                                    options=params["options"])
                self.state["status"] = "Needs review"
        elif "id" in msg:
            self.send(id=ident, error={"code": -32601, "message": "Unsupported method"})
        elif active and method == "session/update":
            update = params["update"]
            kind = update["sessionUpdate"]
            if kind == "agent_message_chunk" and update["content"]["type"] == "text":
                self.state["text"] += update["content"]["text"]
            elif kind in ("tool_call", "tool_call_update"):
                self.state["tools"].setdefault(update["toolCallId"], {}).update(update)

    def run(self):
        if self.turn is not None or self.state["status"].startswith("Disconnected"):
            raise web.HTTPConflict()
        self.turn = self.next_id
        self.next_id += 1
        self.state.update(status="Running", tools={}, text="")
        self.send(id=self.turn, method="session/prompt", params={"sessionId": self.session,
                  "prompt": [{"type": "text", "text": PROMPT}]})

    def decide(self, key, choice):
        # No await between validation and removal: one event loop claims the decision.
        requests = self.state["decisions"]
        if key not in requests:
            raise web.HTTPConflict()
        if choice not in [o["optionId"] for o in requests[key]["options"]]:
            raise web.HTTPBadRequest()
        request = requests.pop(key)
        self.state["status"] = "Needs review" if requests else "Running"
        self.send(id=request["id"], result={"outcome": {"outcome": "selected", "optionId": choice}})

    def cancel(self):
        if self.turn is None or self.state["status"] == "Cancelling":
            raise web.HTTPConflict()
        self.state["status"] = "Cancelling"
        self.send(method="session/cancel", params={"sessionId": self.session})
        if self.stall and hasattr(self, "stalled_id"):
            self.send(id=self.stalled_id, result={"outcome": {"outcome": "cancelled"}})
            del self.stalled_id
        for req in self.state["decisions"].values():
            self.send(id=req["id"], result={"outcome": {"outcome": "cancelled"}})
        self.state["decisions"].clear()
        for tool in self.state["tools"].values():
            if tool.get("status") in ("pending", "in_progress"):
                tool["status"] = "cancelled"


def app_for(bridge):
    @web.middleware
    async def auth(request, handler):
        if request.host not in ("127.0.0.1:8765", "localhost:8765"):
            raise web.HTTPForbidden()
        if request.path not in ("/", "/events") and request.headers.get("Authorization") != "Bearer " + bridge.token:
            raise web.HTTPUnauthorized()
        return await handler(request)

    app = web.Application(middlewares=[auth])

    async def home(request):
        return web.FileResponse(HERE / "index.html")

    async def api(request):
        action = request.match_info["action"]
        if action == "run":
            bridge.run()
        elif action == "cancel":
            bridge.cancel()
        else:
            body = await request.json()
            bridge.decide(body.get("key", ""), body.get("choice"))
        return web.json_response(bridge.state)

    async def snapshot(request):
        return web.json_response(bridge.state)

    async def events(request):
        if request.headers.get("Origin") != "http://" + request.host:
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=15)
        await ws.prepare(request)
        queue = asyncio.Queue(maxsize=1)
        try:
            if await ws.receive_str(timeout=5) != bridge.token:
                await ws.close(code=1008)
                return ws
            bridge.screens.add(queue)
            async def snapshots():
                while True:
                    await ws.send_json(bridge.state)
                    await queue.get()
            sender = asyncio.create_task(snapshots())
            try:
                async for _ in ws:
                    pass
            finally:
                sender.cancel()
                await asyncio.gather(sender, return_exceptions=True)
        finally:
            bridge.screens.discard(queue)
        return ws

    app.router.add_get("/", home)
    app.router.add_get("/events", events)
    app.router.add_get("/session", snapshot)
    app.router.add_post("/{action:run|cancel|decide}", api)
    return app


async def main(args):
    bridge = Bridge(args.agent, args.stall)
    runner = web.AppRunner(app_for(bridge))
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        for name in ("register.csv", "weekly.csv"):
            shutil.copyfile(HERE / "data" / name, folder / name)
        try:
            await bridge.start(folder)
            await runner.setup()
            await web.TCPSite(runner, "127.0.0.1", 8765).start()
            print("Private link: http://127.0.0.1:8765/#" + bridge.token, flush=True)
            await asyncio.Event().wait()
        finally:
            await runner.cleanup()
            await bridge.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=COMMANDS, default="sim")
    parser.add_argument("--stall", action="store_true")
    args = parser.parse_args()
    if args.stall and args.agent != "sim":
        parser.error("--stall is simulator-only")
    try:
        asyncio.run(main(args))
    except KeyboardInterrupt:
        pass
