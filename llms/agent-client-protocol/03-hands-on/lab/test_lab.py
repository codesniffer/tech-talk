import asyncio
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import sys

from aiohttp import web

from bridge import Bridge, HERE, Workspace


class Lab(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        for name in ("weekly.csv", "register.csv"):
            shutil.copy(HERE / "data" / name, self.folder)
        self.b = Bridge()
        self.addAsyncCleanup(self.b.close)
        self.state = self.b.state
        await self.b.start(self.folder)

    async def wait(self, status):
        async with asyncio.timeout(6):
            while not self.state["status"].startswith(status):
                await asyncio.sleep(.01)

    async def question(self):
        self.b.run()
        await self.wait("Needs review")
        return next(iter(self.state["decisions"]))

    async def test_approval(self):
        key = await self.question()
        self.assertEqual(self.state["decisions"][key]["id"], 91)
        with self.assertRaises(web.HTTPBadRequest):
            self.b.decide(key, "unknown")
        self.b.decide(key, "once")
        with self.assertRaises(web.HTTPConflict):
            self.b.decide(key, "no")
        await self.wait("end_turn")
        self.assertIn("Gap $6,000", self.state["text"])
        self.assertEqual(len(self.state["tools"]), 1)
        self.assertEqual(self.state["events"].count("→ response #91"), 1)
        self.assertEqual(self.state["events"][-1], "← response #7")

    async def test_cancel_and_reject(self):
        old = await self.question()
        with self.assertRaises(web.HTTPConflict):
            self.b.run()
        self.b.cancel()
        await self.wait("cancelled")
        current = await self.question()
        with self.assertRaises(web.HTTPConflict):
            self.b.decide(old, "once")
        self.b.decide(current, "no")
        await self.wait("end_turn")
        self.assertIn("declined", self.state["text"])

    async def test_changed_rows(self):
        path = self.folder / "weekly.csv"
        rows = path.read_text().splitlines()
        path.write_text("\n".join(rows[:-1]))
        self.b.decide(await self.question(), "once")
        await self.wait("end_turn")
        self.assertIn("Gap $0", self.state["text"])
        path.write_text("\n".join(rows[:-1] + ["North,1042,5900"]))
        self.b.decide(await self.question(), "once")
        await self.wait("end_turn")
        self.assertIn("Review North 1042", self.state["text"])

    async def test_bounded_stall(self):
        self.b.stall = True
        self.b.run()
        await self.wait("Stalled")
        self.assertEqual(self.b.turn, 7)
        await self.wait("cancelled")
        self.assertFalse(self.state["decisions"])


class LiveGate(unittest.IsolatedAsyncioTestCase):
    async def test_handshake_alone_is_not_enough(self):
        # A stand-in checks the gate without using a provider or a real credential.
        script = """
import json, sys
for line in sys.stdin:
    m = json.loads(line)
    i = m["id"]
    if i == 3:
        print(json.dumps({"jsonrpc":"2.0","method":"session/update","params":{
            "sessionId":"demo","update":{"sessionUpdate":"agent_message_chunk",
            "content":{"type":"text","text":sys.argv[1]}}}}), flush=True)
    print(json.dumps({"jsonrpc":"2.0","id":i,"result":{
        1:{"protocolVersion":1},2:{"sessionId":"demo"},3:{"stopReason":"end_turn"}}[i]}), flush=True)
"""
        with tempfile.TemporaryDirectory() as folder:
            w = Workspace(Path(folder))
            try:
                with patch("bridge.command", return_value=[sys.executable, "-c", script, "Sign in"]):
                    with self.assertRaises(web.HTTPBadGateway):
                        await w.create("claude")
                self.assertFalse(w.snapshot())
                with patch("bridge.command", return_value=[sys.executable, "-c", script, "ACP_OK"]):
                    chat = await w.create("codex")
                self.assertEqual(chat.state["status"], "Ready")
                self.assertEqual(chat.state["text"], "")
            finally:
                await w.close()


if __name__ == "__main__":
    unittest.main()
