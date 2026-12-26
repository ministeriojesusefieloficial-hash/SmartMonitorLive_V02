import asyncio,array,socket,sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"servidor"))
from engine import Hub,decode
from mixer import Slot,new_slots,load_scenes,save_scenes,grade_rtt
from aiohttp import ClientSession,WSServerHandshakeError
import numpy as np
PCM=np.tile(np.array([12000,-8000],dtype="<i2"),240).tobytes()

class TestMixer(unittest.TestCase):
    def test_independent_gain_and_mute(self):
        a=Slot("Voz",volume=50,route=2);b=Slot("Teclas",volume=80,route=2)
        a.process(PCM);b.process(PCM)
        self.assertEqual(np.frombuffer(a.process(PCM),dtype="<i2")[0],6000)
        self.assertEqual(np.frombuffer(b.process(PCM),dtype="<i2")[0],9600)
        a.update(mute=True);a.process(PCM)
        self.assertEqual(np.max(np.abs(np.frombuffer(a.process(PCM),dtype="<i2"))),0)
        self.assertEqual(np.frombuffer(b.process(PCM),dtype="<i2")[0],9600)
    def test_eq_frequency(self):
        s=Slot("Voz",route=2,volume=50);f=np.arange(48000);pcm=(np.sin(2*np.pi*1000*f/48000)*4000).astype("<i2")
        data=np.column_stack([pcm,pcm]).astype("<i2")
        def rms():
            for i in range(0,len(data),96):x=np.frombuffer(s.process(data[i:i+96].tobytes()),dtype="<i2").astype(float)
            return np.sqrt(np.mean(x*x))
        before=rms();s.update(eq=[0,0,6,0,0]);after=rms()
        self.assertTrue(1.8<after/before<2.2)
    def test_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"scene.json";a=new_slots();a[0].update(name="Vocalista",volume=73)
            save_scenes({"Culto":[s.data() for s in a]},p);b=new_slots(load_scenes(p)["Culto"])
            self.assertEqual(b[0].name,"Vocalista");self.assertEqual(b[0].volume,73);self.assertNotEqual(b[0].token,a[0].token)
    def test_pairing_and_stats(self):
        slots=new_slots();slots[0].update(volume=50,route=2);slots[1].update(volume=80,route=2)
        h=Hub("127.0.0.1",0,0,slots=slots);h.start()
        async def test():
            async with ClientSession() as sess:
                base=f"http://127.0.0.1:{h.http_port}"
                async with sess.get(base+"/profile?join="+slots[0].token) as res:
                    self.assertEqual((await res.json())["name"],slots[0].name)
                with self.assertRaises(WSServerHandshakeError):await sess.ws_connect(base+"/ws?join=bad")
                async with sess.ws_connect(base+"/ws?join="+slots[0].token) as a,sess.ws_connect(base+"/ws?join="+slots[1].token) as b:
                    with self.assertRaises(WSServerHandshakeError):await sess.ws_connect(base+"/ws?join="+slots[0].token)
                    await a.send_json({"type":"ping","at":123})
                    self.assertEqual((await a.receive_json())["at"],123)
                    await a.send_json({"type":"stats","rtt":4,"queue":20,"cuts":0})
                    await asyncio.sleep(.05)
                    self.assertEqual(h.slot_status(slots[0])[0][2],4)
                    h.submit(PCM);h.submit(PCM)
                    for ws,expected in [(a,6000),(b,9600)]:
                        await ws.receive(timeout=2)
                        packet=(await ws.receive(timeout=2)).data
                        self.assertEqual(np.frombuffer(decode(packet)[2],dtype="<i2")[0],expected)
        try:asyncio.run(test())
        finally:h.stop()
    def test_udp_slot_pin(self):
        slots=new_slots();h=Hub("127.0.0.1",0,0,slots=slots);h.start()
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.settimeout(1)
        try:
            s.sendto(f"HELLO|{slots[2].pin}|Músico|0|5|12".encode(),("127.0.0.1",h.udp_port))
            self.assertEqual(s.recv(32),b"OK")
            self.assertEqual(h.slot_status(slots[2])[0][2],5)
        finally:s.close();h.stop()
if __name__=="__main__":unittest.main()
