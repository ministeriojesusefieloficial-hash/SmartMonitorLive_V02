import asyncio, array, socket, sys, time, unittest, tempfile, wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"servidor"))
from engine import Hub,encode,decode,route_pcm
from medir_latencia import measure
from aiohttp import ClientSession,WSServerHandshakeError

PCM=array.array('h',[1000,-500]*240).tobytes()
def pause_until(fn,timeout=2):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if fn():return
        time.sleep(.01)
    raise AssertionError("timeout")
class TestEngine(unittest.TestCase):
    def test_codec_routes(self):
        self.assertEqual(decode(encode(123,PCM)),(123,240,PCM))
        for route,expected in [(0,[1000,1000]),(1,[-500,-500]),(2,[1000,-500]),(3,[250,250])]:
            v=array.array('h');v.frombytes(route_pcm(PCM,route))
            self.assertEqual(list(v[:2]),expected)
        with self.assertRaises(ValueError):decode(encode(1,PCM)+b"x")
    def test_udp_multi_and_access(self):
        h=Hub("127.0.0.1",0,0);h.start()
        sockets=[socket.socket(socket.AF_INET,socket.SOCK_DGRAM) for _ in range(3)]
        try:
            for sock,pin,name in zip(sockets,[h.pin,h.pin,"bad"],["Alice","Bob","Denied"]):
                sock.settimeout(.5);sock.sendto(f"HELLO|{pin}|{name}".encode(),("127.0.0.1",h.udp_port))
            for sock in sockets[:2]:self.assertEqual(sock.recvfrom(100)[0],b"OK")
            pause_until(lambda:len(h.snapshot())==2)
            for k,n,*_ in h.snapshot():h.set_route(k,0 if n=="Alice" else 1)
            # blocos parciais: o envio monta exatamente 240 frames.
            h.submit(PCM[:256]);h.submit(PCM[256:])
            for sock,route in zip(sockets[:2],[0,1]):
                seq,frames,data=decode(sock.recvfrom(1024)[0])
                self.assertEqual(frames,240);self.assertEqual(seq,0);self.assertEqual(data,route_pcm(PCM,route))
            with self.assertRaises(socket.timeout):sockets[2].recvfrom(1024)
        finally:
            for s in sockets:s.close()
            h.stop()
    def test_websocket(self):
        h=Hub("127.0.0.1",0,0);h.start()
        async def run():
            async with ClientSession() as s:
                url=f"http://127.0.0.1:{h.http_port}"
                async with s.get(url) as r:
                    self.assertEqual(r.status,200);self.assertIn("SmartMonitor",await r.text())
                with self.assertRaises(WSServerHandshakeError):
                    await s.ws_connect(url+"/ws?pin=bad")
                async with s.ws_connect(url+f"/ws?pin={h.pin}&name=Cell") as ws:
                    pause_until(lambda:len(h.snapshot())==1)
                    h.set_route(h.snapshot()[0][0],2)
                    h.submit(PCM)
                    msg=await ws.receive(timeout=2)
                    self.assertEqual(decode(msg.data)[2],PCM)
        try:asyncio.run(run())
        finally:h.stop()
    def test_measure_known_delay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"known.wav";rate=48000
            s=array.array('h',[0]*(rate*5*2))
            for sec in range(4):
                i=rate*sec+1000;s[2*i]=12000;s[2*(i+672)+1]=12000
            with wave.open(str(path),"wb") as w:
                w.setnchannels(2);w.setsampwidth(2);w.setframerate(rate);w.writeframes(s.tobytes())
            self.assertEqual(measure(str(path))["mediana_ms"],14.0)
if __name__=="__main__":unittest.main(verbosity=2)
