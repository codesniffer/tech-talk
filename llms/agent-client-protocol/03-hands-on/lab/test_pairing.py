"""Exercise the actual HTTPS listener on loopback, without exposing a LAN port."""
import asyncio
from base64 import b64decode
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from bridge import Workspace, app_for
from pairing import Pairing


class Phone(unittest.IsolatedAsyncioTestCase):
    async def test_lifecycle(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        workspace = Workspace(Path(temp.name))
        self.addAsyncCleanup(workspace.close)
        await workspace.create()
        origin = "https://127.0.0.1:8766"
        headers = {"Host": "127.0.0.1:8765", "Authorization": "Bearer " + workspace.token}
        with patch("pairing.addresses", return_value={"127.0.0.1": "Local test"}):
            async with TestClient(TestServer(app_for(workspace))) as client:
                async def control(op, **body):
                    resp = await client.post("/" + op, headers=headers, json=body)
                    self.assertEqual(resp.status, 200)
                    return await resp.json()
                self.assertEqual((await control("status"))["phase"], "off")
                info = await control("start", address="127.0.0.1")
                self.assertTrue(b64decode(info["qr"]).startswith(b"\x89PNG"))
                pin = aiohttp.Fingerprint(bytes.fromhex(info["fingerprint"].replace(":", "")))
                ticket = info["url"].split("#pair=")[1]
                async with aiohttp.ClientSession(headers={"Origin": origin}) as phone:
                    async def claim():
                        return await phone.post(origin + "/pair", ssl=pin, json={"ticket":ticket})
                    res = await claim()
                    body = await res.json()
                    self.assertEqual((await claim()).status, 403)
                    self.assertEqual((await phone.get(origin + "/sessions", ssl=pin, headers={
                        "Authorization": "Bearer " + workspace.token})).status, 401)
                    phone.headers["Authorization"] = "Bearer " + body["secret"]
                    self.assertEqual((await phone.get(origin + "/sessions", ssl=pin)).status, 401)
                    pending = await control("status")
                    self.assertEqual(body["code"], pending["code"])
                    await control("approve", attempt=pending["attempt"])
                    self.assertEqual((await phone.get(origin + "/sessions", ssl=pin)).status, 200)
                    self.assertEqual((await phone.post(origin + "/start", ssl=pin)).status, 404)
                    async with phone.ws_connect(origin + "/events", ssl=pin) as ws:
                        await ws.send_str(body["secret"])
                        self.assertEqual(len((await ws.receive_json())["chats"]), 1)
                        stop = asyncio.create_task(control("stop"))
                        await asyncio.wait_for(ws.receive(), 3)
                        self.assertEqual((await stop)["phase"], "off")
                    with self.assertRaises(aiohttp.ClientError):
                        await phone.get(origin + "/sessions", ssl=pin)
                with patch.object(Pairing, "invite_seconds", .05):
                    await control("start", address="127.0.0.1")
                    await asyncio.sleep(.25)
                    self.assertEqual((await control("status"))["phase"], "off")
