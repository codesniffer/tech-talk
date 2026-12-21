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


def plan_text(folder):
    with zipfile.ZipFile(folder / "dhaka-plan.docx") as doc:
        return doc.read("word/document.xml").decode()


class Chat(unittest.IsolatedAsyncioTestCase):
    """One simulator chat in a fresh trip folder."""
    ask = False

    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        shutil.copy(HERE / "data" / "saved-places.csv", self.folder)
        self.b = Bridge(ask=self.ask)
        self.addAsyncCleanup(self.b.close)
        self.state = self.b.state
        await self.b.start(self.folder)

    async def wait(self, status, b=None):
        state = (b or self.b).state
        async with asyncio.timeout(6):
            while not state["status"].startswith(status):
                await asyncio.sleep(.01)

    async def turn(self, prompt, b=None):
        (b or self.b).run(prompt)
        await self.wait("end_turn", b)
        return (b or self.b).state["text"]


class Simulator(Chat):
    async def test_plan_writes_the_file(self):
        text = await self.turn("Plan the weekend")
        self.assertIn("Day 1 · Friday · Old Dhaka: Lalbagh Fort", text)
        self.assertIn("Saved to dhaka-plan.docx.", text)
        self.assertIn("Hatirjheel lake walk", plan_text(self.folder))
        titles = [t["title"] for t in self.state["tools"].values()]
        self.assertEqual(titles, ["Read saved-places.csv", "Write dhaka-plan.docx"])
        self.assertTrue(all(t["status"] == "completed" for t in self.state["tools"].values()))
        self.assertNotIn("← session/request_permission #91", self.state["events"])
        self.assertEqual(self.state["events"][-1], "← response #7")
        self.assertTrue(self.state["session"].startswith("sim-"))
        self.assertEqual(self.state["agent"], "Simulator 2.0")

    async def test_swap_reads_the_plan_from_the_folder(self):
        self.assertIn("Ask an agent to plan", await self.turn("Swap day 2 and day 3"))
        self.assertFalse((self.folder / "dhaka-plan.docx").exists())
        await self.turn("Plan the weekend")
        text = await self.turn("Swap day 2 and day 3")
        self.assertIn("Day 2 · Saturday · Gulshan", text)
        self.assertIn("Day 3 · Sunday · Shahbag", text)
        self.assertIn("Day 2 · Saturday · Gulshan", plan_text(self.folder))

    async def test_memory_is_per_session(self):
        self.assertIn("new conversation", await self.turn("What did I ask you before?"))
        await self.turn("Plan the weekend")
        self.assertIn("· Plan the weekend", await self.turn("What did I ask you before?"))

    async def test_changed_places(self):
        path = self.folder / "saved-places.csv"
        rows = path.read_text().splitlines()
        path.write_text("\n".join(r + "Friday" if r.startswith("Ahsan Manzil") else r for r in rows))
        text = await self.turn("Plan the weekend")
        self.assertIn("Ahsan Manzil is closed on Friday. Moved to Saturday.", text)
        path.write_text("\n".join(rows + ["Lalbagh Fort,Old Dhaka,"]))
        self.assertIn("Lalbagh Fort is listed twice", await self.turn("Plan the weekend"))

    async def test_busy_and_cancel(self):
        self.assertIn("only know a few requests", await self.turn("Hello"))
        with self.assertRaises(web.HTTPConflict):
            self.b.cancel()


class Approval(Chat):
    """Live agents may ask before they write. The simulator does too with --ask."""
    ask = True

    async def test_approve_reject_and_late_answer(self):
        self.b.run("Plan the weekend")
        await self.wait("Needs review")
        key = next(iter(self.state["decisions"]))
        with self.assertRaises(web.HTTPBadRequest):
            self.b.decide(key, "unknown")
        self.b.decide(key, "allow-once")
        with self.assertRaises(web.HTTPConflict):
            self.b.decide(key, "reject-once")
        await self.wait("end_turn")
        self.assertTrue((self.folder / "dhaka-plan.docx").exists())
        (self.folder / "dhaka-plan.docx").unlink()
        self.b.run("Plan the weekend")
        await self.wait("Needs review")
        self.b.cancel()
        await self.wait("cancelled")
        self.b.run("Plan the weekend")
        await self.wait("Needs review")
        self.b.decide(next(iter(self.state["decisions"])), "reject-once")
        await self.wait("end_turn")
        self.assertIn("declined", self.state["text"])
        self.assertFalse((self.folder / "dhaka-plan.docx").exists())


class Messages(unittest.IsolatedAsyncioTestCase):
    async def test_new_message_starts_a_new_paragraph(self):
        b = Bridge()
        b.session, b.turn = "s", 7
        b.state["status"] = "Running"
        b.message, b.split = None, False
        def chunk(text, mid=None):
            u = {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": text}}
            if mid:
                u["messageId"] = mid
            b.dispatch({"method": "session/update", "params": {"sessionId": "s", "update": u}})
        chunk("I'll look.", "m1"); chunk(" Then", "m1"); chunk("Found it.", "m2")
        b.dispatch({"method": "session/update", "params": {"sessionId": "s", "update": {
            "sessionUpdate": "tool_call", "toolCallId": "t", "title": "Read", "status": "pending"}}})
        chunk("Done.")
        self.assertEqual(b.state["text"], "I'll look. Then\n\nFound it.\n\nDone.")


class SharedFolder(unittest.IsolatedAsyncioTestCase):
    async def test_second_agent_sees_files_not_chat(self):
        with tempfile.TemporaryDirectory() as folder:
            w = Workspace(Path(folder))
            try:
                first, second = await w.create(), await w.create()
                self.assertNotEqual(first.session, second.session)
                first.run("Plan the weekend")
                await Chat.wait(self, "end_turn", first)
                self.assertEqual([f["name"] for f in w.snapshot()["files"]],
                                 ["dhaka-plan.docx", "saved-places.csv"])
                second.run("What did I ask you before?")
                await Chat.wait(self, "end_turn", second)
                self.assertIn("new conversation", second.state["text"])
                second.run("Swap day 2 and day 3")
                await Chat.wait(self, "end_turn", second)
                self.assertIn("Day 2 · Saturday · Gulshan", second.state["text"])
            finally:
                await w.close()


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
                self.assertFalse(w.snapshot()["chats"])
                for mode in ("codex", "kiro"):
                    with patch("bridge.command", return_value=[sys.executable, "-c", script, "ACP_OK"]):
                        chat = await w.create(mode)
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
