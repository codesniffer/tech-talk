"""Integration test using a temporary loopback port and two simulator sessions."""
import asyncio
from pathlib import Path
import tempfile

from aiohttp.test_utils import TestClient, TestServer
from bridge import Workspace, app_for


async def test(folder):
    workspace = Workspace(folder)
    try:
        first = await workspace.create()
        async with TestClient(TestServer(app_for(workspace))) as client:
            headers = {"Host": "127.0.0.1:8765"}
            assert (await client.get("/sessions", headers=headers)).status == 401
            headers["Authorization"] = "Bearer " + workspace.token

            async def post(action, **data):
                return await client.post("/" + action, headers=headers, json=data)

            assert (await post("new", mode="codex")).status == 400
            second = (await (await post("new", mode="sim")).json())["key"]
            assert (await post("run", key=first.key, prompt="Plan the weekend")).status == 200
            for _ in range(100):
                data = await (await client.get("/sessions", headers=headers)).json()
                if data[0]["decisions"]:
                    break
                await asyncio.sleep(.01)
            assert len(data) == 2 and not data[1]["history"]
            decision = next(iter(data[0]["decisions"]))
            assert (await post("decide", key=second, decision=decision, choice="allow-once")).status == 409
            results = await asyncio.gather(*(post("decide", key=first.key, decision=decision,
                                                  choice=v) for v in ("allow-once", "reject-once")))
            assert sorted(r.status for r in results) == [200, 409]
            assert first.state["events"].count("→ response #91") == 1
            assert (await post("close", key=second)).status == 200
            print("Passed: authentication, confirmation, chat isolation and competing replies")
    finally:
        await workspace.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(test(Path(folder)))
