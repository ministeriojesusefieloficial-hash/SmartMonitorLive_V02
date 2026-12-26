import asyncio, sys, unittest
from pathlib import Path
from aiohttp import ClientSession
sys.path.insert(0,str(Path(__file__).parents[1]/"servidor"))
from engine import Hub
from mixer import new_slots

class FadersCelular(unittest.TestCase):
    def test_mix_pelo_websocket(self):
        slots=new_slots(); h=Hub("127.0.0.1",0,0,slots=slots); h.start()
        async def run():
            async with ClientSession() as s:
                async with s.ws_connect(f"http://127.0.0.1:{h.http_port}/ws?join={slots[0].token}") as ws:
                    await ws.send_json({"type":"mix","vol_a":33,"vol_b":150})
                    await ws.send_json({"type":"ping","at":1})
                    return await ws.receive_json(timeout=3)
        try: r=asyncio.run(run())
        finally: h.stop()
        self.assertEqual((r["vol_a"],r["vol_b"],r["split"]),(33,100,True))
        self.assertNotEqual(slots[1].vol_a,33)
