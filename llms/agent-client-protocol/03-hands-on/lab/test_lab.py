import asyncio
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile
from unittest.mock import patch
import sys

from aiohttp import web

from bridge import Bridge, HERE, Workspace


class Lab(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        shutil.copy(HERE / "data" / "saved-places.csv", self.folder)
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
        self.b.decide(key, "allow-once")
        with self.assertRaises(web.HTTPConflict):
            self.b.decide(key, "reject-once")
        await self.wait("end_turn")
        self.assertIn("Day 1 · Friday · Old Dhaka: Lalbagh Fort", self.state["text"])
        self.assertIn("Saved to dhaka-plan.docx.", self.state["text"])
        with zipfile.ZipFile(self.folder / "dhaka-plan.docx") as doc:
            self.assertIn("Hatirjheel lake walk", doc.read("word/document.xml").decode())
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
            self.b.decide(old, "allow-once")
        self.b.decide(current, "reject-once")
        await self.wait("end_turn")
        self.assertIn("declined", self.state["text"])
        self.assertFalse((self.folder / "dhaka-plan.docx").exists())

    async def test_changed_places(self):
        path = self.folder / "saved-places.csv"
        rows = path.read_text().splitlines()
        closed = [r + "Friday" if r.startswith("Ahsan Manzil") else r for r in rows]
        path.write_text("\n".join(closed))
        self.b.decide(await self.question(), "allow-once")
        await self.wait("end_turn")
        self.assertIn("Ahsan Manzil is closed on Friday. Moved to Saturday.", self.state["text"])
        self.assertIn("Day 2 · Saturday · Shahbag: Ahsan Manzil, National Museum, Dhaka University campus",
                      self.state["text"])
        path.write_text("\n".join(rows + ["Lalbagh Fort,Old Dhaka,"]))
        self.b.run("Plan the weekend, and swap day 2 and day 3.")
        await self.wait("Needs review")
        self.b.decide(next(iter(self.state["decisions"])), "allow-once")
        await self.wait("end_turn")
        self.assertIn("Lalbagh Fort is listed twice", self.state["text"])
        self.assertIn("Day 2 · Saturday · Gulshan", self.state["text"])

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
                # Some agents print a notice before the reply.
                with patch("bridge.command", return_value=[sys.executable, "-c", script, "Note: model fallback.\nACP_OK"]):
                    chat = await w.create("claude")
                self.assertEqual(chat.state["status"], "Ready")
            finally:
                await w.close()


if __name__ == "__main__":
    unittest.main()
