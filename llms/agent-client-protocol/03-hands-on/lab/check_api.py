import asyncio
from aiohttp.test_utils import TestClient, TestServer
from bridge import Bridge, app_for, HERE

async def test():
    b=Bridge()
    await b.start(HERE/'data')
    try:
        async with TestClient(TestServer(app_for(b))) as c:
            h={'Host':'127.0.0.1:8765'}
            assert (await c.get('/session',headers=h)).status==401
            h['Authorization']='Bearer '+b.token
            assert (await c.post('/run',headers=h)).status==200
            for _ in range(100):
                data=await (await c.get('/session',headers=h)).json()
                if data['decisions']: break
                await asyncio.sleep(.01)
            key=next(iter(data['decisions']))
            responses=await asyncio.gather(*(c.post('/decide',headers=h,json=dict(key=key,choice=v)) for v in ('once','no')))
            assert sorted(r.status for r in responses)==[200,409]
            assert b.state['events'].count('→ response #91')==1
            print('Passed: 401 without auth; racing replies 200 and 409')
    finally:
        await b.close()
asyncio.run(test())
