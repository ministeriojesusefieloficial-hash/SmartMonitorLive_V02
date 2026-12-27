import array,socket,sys,threading,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"servidor"))
from engine import Hub,decode

class FiveReceivers(unittest.TestCase):
    def test_five_receivers(self):
        h=Hub("127.0.0.1",0,0);h.start()
        sockets=[socket.socket(socket.AF_INET,socket.SOCK_DGRAM) for _ in range(5)]
        result=[[] for _ in sockets];threads=[]
        try:
            for i,s in enumerate(sockets):
                s.settimeout(.75)
                s.sendto(f"HELLO|{h.pin}|Client{i}".encode(),("127.0.0.1",h.udp_port))
                self.assertEqual(s.recvfrom(32)[0],b"OK")
            def reader(i,s):
                while len(result[i])<500:
                    try:
                        seq=decode(s.recvfrom(1024)[0])[0]
                        if seq not in result[i]: result[i].append(seq)  # ignora o reenvio
                    except socket.timeout: break
            for i,s in enumerate(sockets):
                t=threading.Thread(target=reader,args=(i,s));t.start();threads.append(t)
            pcm=array.array('h',[1000,-500]*240).tobytes()
            deadline=time.perf_counter()
            for j in range(500):
                h.submit(pcm);deadline+=.002;time.sleep(max(0,deadline-time.perf_counter()))
            for t in threads:t.join()
            for r in result:self.assertEqual(r,list(range(500)))
            self.assertEqual(h.drops,0)
        finally:
            for s in sockets:s.close()
            h.stop()
if __name__=="__main__":unittest.main(verbosity=2)
