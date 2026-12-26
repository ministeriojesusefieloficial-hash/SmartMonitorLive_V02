import asyncio, sys, tempfile, unittest
from pathlib import Path
from aiohttp import ClientSession
sys.path.insert(0,str(Path(__file__).parents[1]/"servidor"))
from engine import Hub
from mixer import new_slots, set_user

class Login(unittest.TestCase):
    def test_login_por_canal(self):
        with tempfile.TemporaryDirectory() as d:
            slots=new_slots(); h=Hub("127.0.0.1",0,0,slots=slots); h.users_path=Path(d)/"u.json"
            set_user(2,"baterista","segredo",h.users_path); h.start()
            async def run():
                async with ClientSession() as s:
                    url=f"http://127.0.0.1:{h.http_port}/login"
                    async with s.post(url,json={"user":"Baterista","password":"segredo"}) as r: ok=await r.json()
                    async with s.post(url,json={"user":"baterista","password":"x"}) as r: return ok,r.status
            try: ok,bad=asyncio.run(run())
            finally: h.stop()
            self.assertEqual((ok["pin"],bad),(slots[2].pin,403))
