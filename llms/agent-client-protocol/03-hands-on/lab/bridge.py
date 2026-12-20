"""The relay: one local user, separate live sessions, many screens. Python 3.11+."""
import argparse
import asyncio
import json
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
import webbrowser

from aiohttp import web
from pairing import Pairing, matches

HERE = Path(__file__).resolve().parent
PROMPT = ("Plan a weekend in Dhaka from saved-places.csv, one area per day. "
          "Save it as dhaka-plan.docx.")
ADAPTERS = {
    "codex": ("codex-acp", "@agentclientprotocol/codex-acp@2.16.1"),
    "claude": ("claude-agent-acp", "@agentclientprotocol/claude-agent-acp@0.118.1"),
}
LOGIN = {"codex": "codex login", "claude": "claude auth login"}


def command(mode):
    if mode == "sim":
        return [sys.executable, str(HERE / "agent.py")]
    binary, package = ADAPTERS[mode]
    installed = shutil.which(binary)
    if installed:
        return [installed]
    npx = shutil.which("npx")
    if not npx:
        raise RuntimeError(f"Install Node.js 22+ or {binary} and restart the lab.")
    return [npx, "--yes", "--ignore-scripts", package]


class Bridge:
    def __init__(self, mode="sim", stall=False):
        self.mode, self.stall = mode, stall
        self.key = secrets.token_hex(8)
        self.state = dict(key=self.key, mode=mode, stall=stall, history=[], title="New chat", status="Connecting", text="", events=[], decisions={}, tools={})
        self.pending = {}
        self.screens = set()
        self.next_id = 7
        self.turn = None
        self.session = None
        self.timer = None
        self.probing = False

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
            *command(self.mode), cwd=cwd, stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, limit=4*1024*1024)
        self.reader = asyncio.create_task(self.read())
        hello = await self.call(1, "initialize", protocolVersion=1, clientCapabilities={})
        if hello["protocolVersion"] != 1:
            raise RuntimeError("Requires ACP v1")
        session = await self.call(2, "session/new", cwd=str(cwd), mcpServers=[])
        self.session = session["sessionId"]
        if self.mode != "sim":
            # A handshake can succeed without a valid provider login.
            self.probing = True
            try:
                result = await self.call(3, "session/prompt", sessionId=self.session,
                    prompt=[{"type": "text", "text": "No tools. Reply with exactly ACP_OK."}])
                # Some agents print a notice (for example a model fallback) before the reply.
                if not self.state["text"].strip().endswith("ACP_OK") or result.get("stopReason") != "end_turn":
                    raise RuntimeError("Live check did not return ACP_OK. Check model access and quota.")
            finally:
                self.probing = False
                self.state["text"] = ""
        self.state["status"] = "Ready"
        self.publish()

    async def close(self):
        if self.timer:
            self.timer.cancel()
        if hasattr(self, "proc"):
            if self.proc.returncode is None:
                self.proc.stdin.close()
                try:
                    await asyncio.wait_for(self.proc.wait(), 2)
                except TimeoutError:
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
            self.state["status"] = "Disconnected · restart the lab"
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
                entry = self.state["history"][-1]
                entry["result"] = self.state["status"]
                if "error" in msg:
                    login = LOGIN.get(self.mode, "restart the lab")
                    self.state["text"] = f"Prompt failed. Check model access, quota and login ({login})."
                entry["answer"] = self.state["text"]
                if self.timer:
                    self.timer.cancel()
            return
        active = ((self.turn is not None or self.probing) and params.get("sessionId") == self.session
                  and self.state["status"] != "Cancelling")
        if method == "session/request_permission":
            if not active or self.probing:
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

    def run(self, prompt=PROMPT):
        if self.turn is not None or self.state["status"].startswith("Disconnected"):
            raise web.HTTPConflict()
        if not self.state["history"]:
            self.state["title"] = prompt[:48]
        self.state["history"].append({"prompt": prompt, "answer": "", "result": ""})
        self.turn = self.next_id
        self.next_id += 1
        self.state.update(status="Running", tools={}, text="")
        self.send(id=self.turn, method="session/prompt", params={"sessionId": self.session,
                  "prompt": [{"type": "text", "text": prompt}]})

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


class Workspace:
    def __init__(self, folder):
        self.folder = folder
        self.token = secrets.token_urlsafe(32)
        self.chats = {}
        self.screens = set()

    async def create(self, mode="sim", stall=False):
        if mode not in ("sim", "codex", "claude") or (stall and mode != "sim"):
            raise web.HTTPBadRequest(text="Unknown agent or exercise.")
        if len(self.chats) >= 8:
            raise web.HTTPConflict(text="Close a chat first. Limit: eight sessions.")
        b = Bridge(mode, stall)
        self.chats[b.key] = b
        cwd = self.folder / b.key
        cwd.mkdir()
        try:
            for name in ("saved-places.csv",):
                shutil.copyfile(HERE / "data" / name, cwd / name)
            await asyncio.wait_for(b.start(cwd), 100)
        except BaseException as exc:
            self.chats.pop(b.key, None)
            await b.close()
            if not isinstance(exc, Exception):
                raise
            if mode == "sim":
                raise web.HTTPBadGateway(text="Simulator failed. Check terminal output.") from exc
            detail = str(exc)
            if "Node.js" in detail:
                message = detail
            elif "auth" in detail.lower() or "login" in detail.lower():
                message = f"Sign-in required. Run {LOGIN[mode]} in a terminal, then retry."
            else:
                message = (f"Live check failed. Check Node.js 22+, network, model access and "
                           f"billing. Run {LOGIN[mode]} and retry. See Setup help.")
            raise web.HTTPBadGateway(text=message) from exc
        b.screens = self.screens
        b.publish()
        return b

    def snapshot(self):
        return [b.state for b in self.chats.values() if b.session and not b.probing]

    async def close(self):
        await asyncio.gather(*(b.close() for b in self.chats.values()))


def app_for(workspace, mobile=None):
    def valid(token):
        return mobile.valid(token) if mobile else matches(token, workspace.token)


    @web.middleware
    async def auth(request, handler):
        hosts = (mobile.host,) if mobile else ("127.0.0.1:8765", "localhost:8765")
        if request.host not in hosts:
            raise web.HTTPForbidden()
        public = ("/", "/events", "/pair") if mobile else ("/", "/events")
        bearer = request.headers.get("Authorization", "")
        if request.path not in public and not (bearer.startswith("Bearer ") and valid(bearer[7:])):
            raise web.HTTPUnauthorized()
        response = await handler(request)
        if not response.prepared:
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Cache-Control"] = "no-store"
        return response

    app = web.Application(middlewares=[auth], client_max_size=64000)

    async def home(request):
        return web.FileResponse(HERE / "index.html")

    async def api(request):
        action = request.match_info["action"]
        body = await request.json()
        if action == "new":
            if body.get("mode") != "sim" and body.get("confirm") is not True:
                raise web.HTTPBadRequest(text="Live agent requires confirmation.")
            chat = await workspace.create(body.get("mode"), body.get("stall", False))
            return web.json_response({"key": chat.key})
        b = workspace.chats.get(body.get("key"))
        if not b or not b.session or b.probing:
            raise web.HTTPConflict(text="Session unavailable.")
        if action == "run":
            text = body.get("prompt", "")
            if not isinstance(text, str) or not 1 <= len(text.strip()) <= 8000:
                raise web.HTTPBadRequest(text="Enter 1–8000 characters.")
            b.run(text.strip())
        elif action == "cancel":
            b.cancel()
        elif action == "close":
            if b.turn is not None:
                raise web.HTTPConflict(text="Stop the active turn first.")
            del workspace.chats[b.key]
            b.publish()
            await b.close()
        else:
            b.decide(body.get("decision", ""), body.get("choice"))
        return web.json_response({"ok": True})

    async def snapshot(request):
        return web.json_response(workspace.snapshot())

    async def events(request):
        if request.headers.get("Origin") != ("https://" if mobile else "http://") + request.host:
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=15)
        await ws.prepare(request)
        queue = asyncio.Queue(maxsize=1)
        try:
            if not valid(await ws.receive_str(timeout=5)):
                await ws.close(code=1008)
                return ws
            if mobile:
                mobile.sockets.add(ws)
            workspace.screens.add(queue)
            async def snapshots():
                while True:
                    await ws.send_json(workspace.snapshot())
                    await queue.get()
            sender = asyncio.create_task(snapshots())
            try:
                async for _ in ws:
                    pass
            finally:
                sender.cancel()
                await asyncio.gather(sender, return_exceptions=True)
        finally:
            workspace.screens.discard(queue)
            if mobile:
                mobile.sockets.discard(ws)
        return ws

    if mobile:
        app.router.add_post("/pair", mobile.redeem)
    else:
        pairing = Pairing(lambda phone: app_for(workspace, phone))
        app.router.add_post("/{op:status|start|approve|stop}", pairing.control)
        async def cleanup(app):
            await pairing.stop()
        app.on_shutdown.append(cleanup)

    app.router.add_get("/", home)
    app.router.add_get("/events", events)
    app.router.add_get("/sessions", snapshot)
    app.router.add_post("/{action:new|run|cancel|decide|close}", api)
    return app


async def main(args):
    with tempfile.TemporaryDirectory() as tmp:
        workspace = Workspace(Path(tmp).resolve())
        runner = web.AppRunner(app_for(workspace), shutdown_timeout=1)
        try:
            await workspace.create(stall=args.stall)
            await runner.setup()
            await web.TCPSite(runner, "127.0.0.1", 8765).start()
            url = "http://127.0.0.1:8765/#" + workspace.token
            print("Private link: " + url, flush=True)
            if not args.no_browser:
                await asyncio.to_thread(webbrowser.open, url)
            await asyncio.Event().wait()
        finally:
            await runner.cleanup()
            await workspace.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--stall", action="store_true")
    try:
        asyncio.run(main(parser.parse_args()))
    except KeyboardInterrupt:
        pass
