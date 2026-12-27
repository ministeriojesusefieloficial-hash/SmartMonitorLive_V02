"""Estado dos retornos, ganho e EQ por destino (processamento PCM16)."""
import hashlib
from dataclasses import dataclass, field
import secrets, threading, math, json, os
from pathlib import Path
import numpy as np
from scipy.signal import sosfilt

FREQ=(80,250,1000,4000,12000)
NAMES=("Cantor 1","Cantor 2","Teclado","Bateria","Baixo","Guitarra")
STATE_PATH=Path(os.getenv("LOCALAPPDATA",Path.home()))/"SmartMonitorLive"/"scenes.json"

def filter_coeffs(gains):
    rows=[]
    for freq,gain in zip(FREQ,gains):
        if abs(gain)<.01:continue
        A=10**(gain/40); w=2*math.pi*freq/48000; alpha=math.sin(w)/(2*1.1); c=math.cos(w)
        a0=1+alpha/A
        rows.append(((1+alpha*A)/a0,-2*c/a0,(1-alpha*A)/a0,1,-2*c/a0,(1-alpha/A)/a0))
    return np.asarray(rows,dtype=np.float64).reshape(-1,6)

@dataclass
class Slot:
    name:str
    route:int=0
    volume:int=50
    vol_a:int=80
    vol_b:int=80
    split:bool=True
    mute:bool=False
    eq:list=field(default_factory=lambda:[0]*5)
    token:str=field(default_factory=lambda:secrets.token_urlsafe(18))
    pin:str=field(default_factory=lambda:f"{secrets.randbelow(1000000):06d}")
    master=1.0; master_mute=False  # master geral, comum a todos os retornos
    peak:int=0
    clipped:int=0
    lock:object=field(default_factory=threading.RLock,repr=False)
    def __post_init__(self):
        self._sos=filter_coeffs(self.eq);self._zi=np.zeros((len(self._sos),2,2))
        self._last_gain=0.
        self._last_ab=(self.vol_a/100,self.vol_b/100)
    def update(self,**kwargs):
        with self.lock:
            if "name" in kwargs:self.name=str(kwargs["name"]).strip()[:40] or "Retorno"
            if "route" in kwargs:self.route=min(4,max(0,int(kwargs["route"])))
            for k in ("vol_a","vol_b"):
                if k in kwargs:setattr(self,k,min(100,max(0,int(kwargs[k]))))
            if "volume" in kwargs:self.volume=min(100,max(0,int(kwargs["volume"])))
            if "mute" in kwargs:self.mute=bool(kwargs["mute"])
            if "eq" in kwargs:
                eq=[min(12,max(-12,float(g))) for g in kwargs["eq"]]
                if len(eq)!=5:raise ValueError("EQ requer 5 bandas")
                if eq!=self.eq:self.eq=eq;self._sos=filter_coeffs(eq);self._zi=np.zeros((len(self._sos),2,2))
    def data(self):
        with self.lock:return dict(name=self.name,route=self.route,volume=self.volume,vol_a=self.vol_a,vol_b=self.vol_b,mute=self.mute,eq=list(self.eq))
    def process(self,raw):
        with self.lock:
            x=np.frombuffer(raw,dtype="<i2").astype(np.float64).reshape(-1,2)
            if self.route==0:x[:,1]=x[:,0]
            elif self.route==1:x[:,0]=x[:,1]
            elif self.route==3 or (self.route==4 and not self.split):x[:,:]=x.mean(axis=1,keepdims=True)
            elif self.route==4:
                # Entrada 1 = instrumentos, 2 = vozes; soma em mono, com rampa.
                ab=(self.vol_a/100,self.vol_b/100)
                ga,gb=(np.linspace(o,n,len(x)) for o,n in zip(self._last_ab,ab))
                x[:]=(x[:,0]*ga+x[:,1]*gb)[:,None]; self._last_ab=ab
            if len(self._sos):x,self._zi=sosfilt(self._sos,x,axis=0,zi=self._zi)
            g=0 if self.mute or Slot.master_mute else self.volume/100*Slot.master
            # Ramp to avoid abrupt volume changes; hard digital ceiling (not SPL protection).
            if g!=self._last_gain:x*=np.linspace(self._last_gain,g,len(x))[:,None]
            else:x*=g
            self._last_gain=g
            self.clipped+=int(np.count_nonzero(np.abs(x)>31129))
            x=np.clip(x,-31129,31129)
            self.peak=int(np.max(np.abs(x),initial=0))
            return x.astype("<i2").tobytes()

def new_slots(data=None):
    out=[]
    for i,name in enumerate(NAMES):
        s=Slot(name,route=4)
        if data and i<len(data):s.update(**data[i])
        while any(x.pin==s.pin for x in out):s.pin=f"{secrets.randbelow(1000000):06d}"
        out.append(s)
    return out

def apply_pairing(slots,path=None,reset=None):
    """Mantém link e PIN de cada retorno entre sessões; reset=índice gera novos."""
    path=path or STATE_PATH.with_name("pareamento.json")
    try:saved=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,ValueError):saved={}
    for i,s in enumerate(slots):
        if i==reset:
            s.token=secrets.token_urlsafe(18);s.pin=f"{secrets.randbelow(1000000):06d}"
        elif str(i) in saved:s.token,s.pin=saved[str(i)]
        saved[str(i)]=[s.token,s.pin]
    save_scenes(saved,path)
    return slots

def _hash(pw,salt):
    return hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(salt),100000).hex()

def load_users(path=None):
    """Um login por retorno. Sem cadastro: usuários 1..6 com a senha de teste 1234."""
    path=path or STATE_PATH.with_name("usuarios.json")
    try:return json.loads(path.read_text(encoding="utf-8"))
    except (OSError,ValueError):pass
    salt=secrets.token_hex(16);h=_hash("1234",salt)
    return {str(i):[str(i+1),salt,h] for i in range(6)}

def set_user(index,user,password,path=None):
    path=path or STATE_PATH.with_name("usuarios.json")
    users=load_users(path);user=user.strip()
    if not user or len(password)<4:raise ValueError("Informe o usuário e uma senha com 4 caracteres ou mais.")
    if any(k!=str(index) and v[0].lower()==user.lower() for k,v in users.items()):raise ValueError("Esse usuário já está em outro canal.")
    salt=secrets.token_hex(16);users[str(index)]=[user,salt,_hash(password,salt)]
    save_scenes(users,path)

def check_login(user,password,path=None):
    for k,(name,salt,h) in load_users(path).items():
        if name.lower()==user.strip().lower() and secrets.compare_digest(h,_hash(password,salt)):return int(k)
    return None

def load_scenes(path=STATE_PATH):
    try:
        data=json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data,dict) and data:return data
    except (OSError,ValueError):pass
    return {"Culto":[s.data() for s in new_slots()]}

def save_scenes(scenes,path=STATE_PATH):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(scenes,ensure_ascii=False,indent=2),encoding="utf-8")
    os.replace(tmp,path)

def grade_rtt(ms):
    if ms is None:return "Sem medição"
    if ms<=6:return "Rede ótima"
    if ms<=18:return "Rede boa"
    if ms<=35:return "Rede instável"
    return "Rede ruim"
