"""Motor PCM/UDP e WebSocket local. Não é um protocolo Internet seguro."""
import array, json, queue, secrets, socket, struct, sys, threading, time
from dataclasses import dataclass, field
from pathlib import Path
from aiohttp import web

RATE=48000
FRAMES=240
HEADER=struct.Struct("!4sIHH")
MAGIC=b"SML1"
UDP_PORT=8766
HTTP_PORT=8765
ROUTES=("Canal 1", "Canal 2", "Estéreo", "Mistura mono", "Instr. + Vozes")
def encode(seq, pcm):
    return HEADER.pack(MAGIC, seq & 0xffffffff, len(pcm)//4, 2)+pcm

def decode(packet):
    magic,seq,frames,ch=HEADER.unpack_from(packet)
    if magic!=MAGIC or ch!=2 or not 1<=frames<=FRAMES or len(packet)!=HEADER.size+frames*4:
        raise ValueError("Pacote inválido")
    return seq,frames,packet[HEADER.size:]

def route_pcm(data, route):
    if route==2: return data
    s=array.array('h'); s.frombytes(data)
    if sys.byteorder!='little': s.byteswap()
    for i in range(0,len(s),2):
        a,b=s[i],s[i+1]
        v=a if route==0 else b if route==1 else (a+b)//2
        s[i]=s[i+1]=v
    if sys.byteorder!='little': s.byteswap()
    return s.tobytes()

@dataclass
class Peer:
    name: str
    kind: str
    route: int=0
    seen: float=field(default_factory=time.monotonic)
    packets: int=0
    queue: object=None
    ws: object=None
    lost: int=0
    slot: object=None
    rtt: object=None
    queue_ms: object=None

class Hub:
    def __init__(self, host="0.0.0.0", udp_port=UDP_PORT, http_port=HTTP_PORT,slots=None):
        self.host=host; self.udp_port=udp_port; self.http_port=http_port
        self.pin=f"{secrets.randbelow(1000000):06d}"
        self.users_path=None; self.previous={}; self.fails={}
        self.slots=slots; self.clients={}; self.lock=threading.RLock()
        self.audio=queue.Queue(32); self.stop_event=threading.Event()
        self.seq=0; self.drops=0; self.capture_flags=0
        self.levels=(0,0); self.loop=None; self.runner=None; self.sock=None; self.threads=[]
        self.started=threading.Event(); self.error=None
    def start(self):
        self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.sock.bind((self.host,self.udp_port)); self.udp_port=self.sock.getsockname()[1]
        self.sock.settimeout(.5)
        for fn in (self._http_thread,self._receive,self._send):
            t=threading.Thread(target=fn,daemon=True); t.start(); self.threads.append(t)
        if not self.started.wait(5) or self.error:
            self.stop(); raise RuntimeError(self.error or "HTTP não iniciou")
    def stop(self):
        self.stop_event.set()
        if self.sock: self.sock.close()
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.loop.stop)
        for t in self.threads: t.join(2)
    def kick(self,slot):
        with self.lock:
            for k,p in list(self.clients.items()):
                if p.slot is slot:
                    self.clients.pop(k)
                    if p.ws is not None and self.loop:
                        self.loop.call_soon_threadsafe(self.loop.create_task,p.ws.close())
    def submit(self,data, channels=2):
        # Callback de captura: nenhuma operação de rede.
        data=bytes(data)
        if channels==1:
            mono=array.array('h'); mono.frombytes(data)
            stereo=array.array('h',(v for x in mono for v in (x,x)))
            data=stereo.tobytes()
        if len(data)%4: return
        try: self.audio.put_nowait(data)
        except queue.Full:
            self.drops+=1
            try: self.audio.get_nowait()
            except queue.Empty: pass
            try: self.audio.put_nowait(data)
            except queue.Full: pass
    def set_route(self,key,route):
        if route not in range(4): return
        with self.lock:
            if key in self.clients: self.clients[key].route=route
    def kick(self,key):
        with self.lock: p=self.clients.pop(key,None)
        if p and p.kind=="Web" and self.loop:
            import asyncio
            asyncio.run_coroutine_threadsafe(p.ws.close(),self.loop)
    def snapshot(self):
        with self.lock:
            return [(k,p.name,p.kind,p.route,p.packets,p.lost) for k,p in self.clients.items()]
    def _auth(self,code,kind):
        # Legacy general PIN operates only in legacy mode. In mixer mode each return has its own credential.
        if self.slots is None:return (secrets.compare_digest(code,self.pin),None)
        for slot in self.slots:
            if secrets.compare_digest(code,slot.token if kind=="Web" else slot.pin):
                return True,slot
        return False,None
    def slot_status(self,slot):
        with self.lock:
            peers=[p for p in self.clients.values() if p.slot is slot]
            return [(p.name,p.kind,p.rtt,p.queue_ms,p.lost) for p in peers]
    def _receive(self):
        while not self.stop_event.is_set():
            try: msg,addr=self.sock.recvfrom(512)
            except socket.timeout: continue
            except OSError: break
            try:
                parts=msg.decode('utf-8').split('|',5)
                if len(parts)<3 or parts[0]!="HELLO": continue
                ok,slot=self._auth(parts[1],"UDP")
                if not ok:continue
                name=parts[2].strip()[:40] or "Android"
                lost=int(parts[3]) if len(parts)>=4 else 0
                with self.lock:
                    if addr not in self.clients:
                        if len(self.clients)>=32 or (slot and any(p.slot is slot for p in self.clients.values())):continue
                        self.clients[addr]=Peer(name,"UDP",slot=slot)
                    if self.clients[addr].slot is not slot:continue
                    p=self.clients[addr]; p.seen=time.monotonic(); p.name=name; p.lost=max(0,lost)
                    if len(parts)>=6:
                        reported=float(parts[4])
                        p.rtt=max(0,min(10000,reported)) if reported>=0 else None
                        p.queue_ms=max(0,min(1000,float(parts[5])))
                # ACK is optional: receiver treats only SML1 as audio.
                self.sock.sendto(b"OK",addr)
            except (UnicodeError,ValueError,OSError): continue
    def _send(self):
        pending=b''
        while not self.stop_event.is_set():
            with self.lock:
                expired=[k for k,p in self.clients.items() if p.kind=="UDP" and time.monotonic()-p.seen>4]
                for k in expired: self.clients.pop(k,None)
            try: data=self.audio.get(timeout=.2)
            except queue.Empty: continue
            samples=array.array('h'); samples.frombytes(data)
            if sys.byteorder!='little': samples.byteswap()
            self.levels=(max(map(abs,samples[::2]),default=0),max(map(abs,samples[1::2]),default=0))
            pending+=data
            complete=(len(pending)//(FRAMES*4))*(FRAMES*4)
            payload,pending=pending[:complete],pending[complete:]
            for pos in range(0,len(payload),FRAMES*4):
                pcm=payload[pos:pos+FRAMES*4]
                seq=self.seq; self.seq=(self.seq+1)&0xffffffff
                cache={}
                with self.lock: peers=list(self.clients.items())
                for key,p in peers:
                    route=p.route
                    k=("slot",id(p.slot)) if p.slot else ("route",route)
                    if k not in cache:
                        samples=p.slot.process(pcm) if p.slot else route_pcm(pcm,route)
                        cache[k]=encode(seq,samples)
                    packet=cache[k]
                    if p.kind=="UDP":
                        try:
                            self.sock.sendto(packet,key); p.packets+=1
                            # Reenvia o pacote anterior: recupera perdas isoladas no Wi-Fi.
                            old=self.previous.get(key); self.previous[key]=packet
                            if old: self.sock.sendto(old,key)
                        except OSError: p.lost+=1
                    elif self.loop:
                        try: self.loop.call_soon_threadsafe(self._web_queue,p,packet)
                        except RuntimeError: pass
    def _web_queue(self,p,packet):
        if p.queue.full():
            try: p.queue.get_nowait(); p.lost+=1
            except Exception: pass
        try: p.queue.put_nowait(packet)
        except Exception: pass
    async def _profile(self,request):
        ok,slot=self._auth(request.query.get("join",""),"Web")
        if not ok or slot is None:raise web.HTTPForbidden()
        return web.json_response({"name":slot.name})
    async def _index(self,request):
        return web.FileResponse(Path(__file__).with_name("receptor.html"))
    async def _login(self,request):
        from mixer import check_login
        ip=request.remote;n,since=self.fails.get(ip,(0,0.))
        if n>=5 and time.monotonic()-since<30:raise web.HTTPTooManyRequests()
        try:
            data=await request.json()
            i=check_login(str(data["user"])[:40],str(data["password"])[:80],self.users_path)
        except (ValueError,KeyError,TypeError):raise web.HTTPBadRequest()
        if i is None or self.slots is None or i>=len(self.slots):
            self.fails[ip]=(n+1 if n<5 else 1,time.monotonic());raise web.HTTPForbidden()
        self.fails.pop(ip,None);s=self.slots[i]
        return web.json_response({"pin":s.pin,"name":s.name})
    async def _ws(self,request):
        import asyncio
        credential=request.query.get("join","") if self.slots is not None else request.query.get("pin","")
        ok,slot=self._auth(credential,"Web")
        if not ok:raise web.HTTPForbidden(text="Pareamento inválido")
        with self.lock:
            if len(self.clients)>=32: raise web.HTTPServiceUnavailable()
            if slot and any(p.slot is slot for p in self.clients.values()):raise web.HTTPConflict(text="Retorno já conectado")
        ws=web.WebSocketResponse(heartbeat=10,max_msg_size=1024)
        await ws.prepare(request)
        key=("web",id(ws)); p=Peer(request.query.get("name","Navegador")[:40],"Web",queue=asyncio.Queue(maxsize=24),ws=ws,slot=slot)
        with self.lock: self.clients[key]=p
        async def writer():
            while not ws.closed:
                packet=await p.queue.get()
                await ws.send_bytes(packet); p.packets+=1
        task=asyncio.create_task(writer())
        try:
            async for msg in ws:
                if msg.type!=web.WSMsgType.TEXT:continue
                try:
                    info=json.loads(msg.data)
                    if info.get("type")=="ping":
                        extra={"split":slot.split and slot.route==4,"vol_a":slot.vol_a,"vol_b":slot.vol_b} if slot else {}
                        await ws.send_json({"type":"pong","at":info["at"],**extra})
                    elif info.get("type")=="mix" and slot:
                        slot.update(**{k:int(info[k]) for k in ("vol_a","vol_b") if k in info})
                    elif info.get("type")=="stats":
                        p.rtt=max(0,min(10000,float(info["rtt"])))
                        p.queue_ms=max(0,min(1000,float(info["queue"])))
                        p.lost=max(0,min(10000000,int(info["cuts"])))
                except (ValueError,TypeError,KeyError,AttributeError):continue
        finally:
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
            with self.lock: self.clients.pop(key,None)
        return ws
    def _http_thread(self):
        import asyncio
        self.loop=asyncio.new_event_loop(); asyncio.set_event_loop(self.loop)
        async def setup():
            app=web.Application()
            app.router.add_get("/",self._index); app.router.add_get("/ws",self._ws); app.router.add_get("/profile",self._profile); app.router.add_post("/login",self._login)
            self.runner=web.AppRunner(app,shutdown_timeout=1); await self.runner.setup()
            site=web.TCPSite(self.runner,self.host,self.http_port); await site.start()
            self.http_port=site._server.sockets[0].getsockname()[1]
        try:
            self.loop.run_until_complete(setup()); self.started.set(); self.loop.run_forever()
        except Exception as ex: self.error=str(ex); self.started.set()
        finally:
            if self.runner:
                async def cleanup():
                    with self.lock: sockets=[p.ws for p in self.clients.values() if p.kind=="Web"]
                    for ws in sockets: await ws.close()
                    await self.runner.cleanup()
                self.loop.run_until_complete(cleanup())
            self.loop.close()
