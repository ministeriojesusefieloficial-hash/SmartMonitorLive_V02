import os
os.environ.setdefault("SD_ENABLE_ASIO","1")
import numpy as np
import sys
import wave
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox,simpledialog
import socket, threading, time, math, array
import sounddevice as sd
import base64,io
from PIL import Image,ImageTk
from ui import MasterStrip,section,ChannelStrip,CustomButton,Toggle,StatusHeader,F,BG,INK,DIM,CY,GREEN
from loopback import Loopback,NAME as DIRETO
from marca import LOGO,ICONE
from engine import Hub,RATE,ROUTES
from mixer import Slot,new_slots,load_scenes,save_scenes,grade_rtt,apply_pairing,load_users,set_user,FREQ

def high_priority():
    """Windows: prioridade alta para reduzir falhas quando o PC está ocupado."""
    try:
        import ctypes
        k=ctypes.windll.kernel32; k.GetCurrentProcess.restype=ctypes.c_void_p
        k.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint32]; k.SetPriorityClass(k.GetCurrentProcess(),0x80)
    except Exception: pass
high_priority()

def ip_addresses():
    ips=set()
    try:
        for v in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
            if not v[4][0].startswith("127."): ips.add(v[4][0])
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1",9)); ips.add(s.getsockname()[0])
    except OSError: pass
    return sorted(ips) or ["127.0.0.1"]

class App:
    def __init__(self,root):
        self.root=root; self.root.title("StageReturn Pro"); self.root.geometry("1280x700");self.root.minsize(1100,620)
        self.hub=None; self.stream=None; self.tone_stop=None; self.devices={}
        self.scenes=load_scenes(); self.scene=tk.StringVar(value=next(iter(self.scenes))); self.slots=apply_pairing(new_slots(self.scenes[self.scene.get()]));self.widgets=[]
        self.root.configure(bg="#000000")
        style=ttk.Style(); style.theme_use("clam")
        style.configure("TFrame",background=BG);style.configure("TLabel",background=BG,foreground=INK,font=F(13))
        style.configure("Title.TLabel",font=F(24,True),foreground=CY)
        style.configure("TButton",padding=7,background="#151c24",foreground=INK,bordercolor="#1c3a55",lightcolor="#26303e",darkcolor="#0c121b")
        style.map("TButton",background=[("active","#123456")])
        style.configure("TCombobox",padding=3,fieldbackground="#101a27",background="#151c24",foreground=INK,arrowcolor=CY,bordercolor="#1c3a55",lightcolor="#1c3a55",darkcolor="#1c3a55")
        style.map("TCombobox",fieldbackground=[("readonly","#101a27")],foreground=[("readonly",INK)])
        root.option_add("*TCombobox*Listbox.background","#101a27");root.option_add("*TCombobox*Listbox.foreground",INK)
        self.icon=tk.PhotoImage(data=ICONE);self.root.iconphoto(True,self.icon)
        self.logo=ImageTk.PhotoImage(Image.open(io.BytesIO(base64.b64decode(LOGO))).resize((230,77),Image.LANCZOS))
        self.header=StatusHeader(root,self.logo);self.header.pack(fill="x",padx=10,pady=(6,0))
        bar=tk.Frame(root,bg=BG);bar.pack(side="bottom",fill="x",padx=10,pady=(0,8))
        side=tk.Frame(root,bg=BG,width=300);side.pack(side="right",fill="y",padx=(0,8),pady=(2,8));side.pack_propagate(False)
        self.master=MasterStrip(side,Slot);self.master.pack(fill="both",expand=True,pady=(6,0))
        self.mixer=tk.Frame(root,bg=BG);self.mixer.pack(fill="both",expand=True,padx=8,pady=8)
        self.panels={}
        def panel(name,title):
            win=tk.Toplevel(root);win.withdraw();win.title(title);win.configure(bg=BG);win.resizable(False,False)
            win.protocol("WM_DELETE_WINDOW",win.withdraw);self.panels[name]=win
            f=ttk.Frame(win,padding=16);f.pack(fill="both",expand=True);ttk.Label(f,text=title,style="Title.TLabel").pack(anchor="w",pady=(0,8));return f
        def show(name):
            win=self.panels[name];win.deiconify();win.lift()
        g=section(side,"ENTRADA DE ÁUDIO")
        self.dev=ttk.Combobox(g,state="readonly",width=30);self.dev.pack(fill="x",pady=3)
        self.dev.bind("<<ComboboxSelected>>",lambda e:self.layout())
        r=tk.Frame(g,bg="#0b121c");r.pack(fill="x")
        tk.Label(r,text="Buffer",bg="#0b121c",fg=INK,font=F(12)).pack(side="left")
        self.buf=ttk.Combobox(r,state="readonly",values=[0,64,96,128,192,256,512],width=5);self.buf.set("256");self.buf.pack(side="left",padx=5)
        CustomButton(r,"Ajustes",lambda:show("in"),w=80,h=28,bg="#0b121c").pack(side="right")
        CustomButton(r,"Atualizar",self.refresh,w=80,h=28,bg="#0b121c").pack(side="right",padx=4)
        g=section(side,"TRANSMISSÃO");r=tk.Frame(g,bg="#0b121c");r.pack(fill="x")
        self.start_btn=CustomButton(r,"▶  Iniciar",lambda:self.start(False),w=130,h=34,tone="green",bg="#0b121c");self.start_btn.pack(side="left")
        self.stop_btn=CustomButton(r,"■  Parar",self.stop,w=130,h=34,bg="#0b121c");self.stop_btn.pack(side="right");self.stop_btn.configure(state="disabled")
        g=section(side,"CENAS");r=tk.Frame(g,bg="#0b121c");r.pack(fill="x")
        self.scene_box=ttk.Combobox(r,textvariable=self.scene,values=list(self.scenes),width=12);self.scene_box.pack(side="left")
        CustomButton(r,"Carregar",self.load_scene,w=76,h=28,bg="#0b121c").pack(side="right")
        CustomButton(r,"Salvar",self.save_scene,w=64,h=28,bg="#0b121c").pack(side="right",padx=4)
        g=section(side,"DIAGNÓSTICO");self.short=tk.Label(g,text="Servidor parado",bg="#0b121c",fg=INK,font=F(12));self.short.pack(anchor="w")
        f=panel("in","Ajustes de entrada")
        self.excl=tk.BooleanVar(value=False);self.mono=tk.BooleanVar(value=False);self.split=tk.BooleanVar(value=False)
        for text,var,cmd in (("WASAPI exclusivo",self.excl,None),("Mono",self.mono,self.layout)):
            Toggle(f,text,var,cmd).pack(anchor="w",pady=2)
        self.gain=1.0
        tk.Scale(f,from_=0,to=18,orient="horizontal",label="Ganho de entrada (dB)",bg=BG,fg=INK,troughcolor="#101a27",activebackground=CY,sliderrelief="flat",highlightthickness=0,command=lambda v:setattr(self,"gain",10**(float(v)/20))).pack(fill="x",pady=4)
        f=panel("diag","Diagnóstico")
        self.info=ttk.Label(f,text="Servidor parado",wraplength=420);self.info.pack(anchor="w",pady=3)
        self.diag=ttk.Label(f,text="Escolha uma entrada ou o teste.",wraplength=420);self.diag.pack(anchor="w",pady=3)
        self.stats=ttk.Label(f,text="Use fone com fio.",wraplength=420);self.stats.pack(anchor="w",pady=3)
        CustomButton(f,"Dicas",self.tips,w=200).pack(anchor="w",pady=6)
        for text,name in (("⚙  Entradas","in"),("▤  Diagnóstico","diag")):
            CustomButton(bar,text,lambda n=name:show(n),w=128).pack(side="left",padx=(0,6))
        self.rec=None
        self.rec_btn=CustomButton(bar,"●  Gravar 20 s",self.record,w=140);self.rec_btn.pack(side="left")
        self.demo_btn=CustomButton(bar,"♪  Teste",lambda:self.start(True),w=128);self.demo_btn.pack(side="left",padx=6)
        self.draw_channels()
        self.refresh();root.protocol("WM_DELETE_WINDOW",self.close);self.tick()
        try:root.state("zoomed")
        except tk.TclError:pass
    def record(self):
        if not self.stream: messagebox.showinfo("Gravação","Inicie a transmissão (não o Teste) antes de gravar.");return
        ch=self.stream.channels; self.rec=(time.monotonic(),[])
        self.rec_btn.configure(state="disabled",text="Gravando…")
        def finish():
            start,blocks=self.rec; self.rec=None; wall=time.monotonic()-start
            self.rec_btn.configure(state="normal",text="Gravar 20 s")
            data=b"".join(blocks); folder=Path.home()/"Downloads"; folder.mkdir(exist_ok=True)
            path=folder/time.strftime("StageReturn_PC_%H%M%S.wav")
            try:
                with wave.open(str(path),"wb") as w:
                    w.setnchannels(ch);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(data)
            except OSError as e: messagebox.showerror("Gravação",str(e));return
            messagebox.showinfo("Gravação",f"Salvo em {path}\nÁudio capturado: {len(data)/(2*ch*RATE):.1f} s em {wall:.1f} s")
        self.root.after(20000,finish)
    def save_scene(self):
        name=self.scene.get().strip() or "Culto"
        self.scenes[name]=[s.data() for s in self.slots]
        try:
            save_scenes(self.scenes);self.scene_box["values"]=list(self.scenes);self.scene.set(name)
            messagebox.showinfo("Cena","Configurações salvas. Credenciais de pareamento não são persistidas.")
        except OSError as e:messagebox.showerror("Cena",str(e))
    def load_scene(self):
        if self.hub:messagebox.showinfo("Cena","Pare a sessão antes de carregar outra cena.");return
        if self.scene.get() not in self.scenes:messagebox.showinfo("Cena","Salve a cena com o novo nome primeiro.");return
        self.slots=apply_pairing(new_slots(self.scenes[self.scene.get()]));self.draw_channels()
    def channels(self):
        if self.mono.get() or self.dev.get()==DIRETO:return 1
        try:return min(2,sd.query_devices(self.devices[self.dev.get()])["max_input_channels"])
        except Exception:return 1
    def layout(self):
        if not self.hub:self.draw_channels()
    def draw_channels(self):
        split=self.split.get() and self.channels()==2
        for w in self.mixer.winfo_children():w.destroy()
        self.widgets=[];self.mixer.rowconfigure(0,weight=1)
        for i,s in enumerate(self.slots):
            s.split=split
            strip=ChannelStrip(self.mixer,i,s,split,None,self.pair,self.equalizer)
            strip.grid(row=0,column=i,sticky="nsew",padx=4);self.mixer.columnconfigure(i,weight=1,uniform="c")
            self.widgets.append(strip)
    def edit_user(self,i):
        user=simpledialog.askstring("Login do canal","Usuário:",initialvalue=load_users()[str(i)][0],parent=self.root)
        if user is None:return
        pw=simpledialog.askstring("Login do canal","Nova senha (mínimo 4):",show="*",parent=self.root)
        if pw is None:return
        try:set_user(i,user,pw)
        except ValueError as ex:messagebox.showerror("Login",str(ex));return
        if self.hub:self.hub.kick(self.slots[i])
        apply_pairing(self.slots,reset=i);self.draw_channels()
    def equalizer(self,slot):
        win=tk.Toplevel(self.root);win.title("Equalizador — "+slot.name);win.configure(bg="#000000");win.geometry("500x350")
        f=ttk.Frame(win,padding=14);f.pack(fill="both",expand=True)
        ttk.Label(f,text="EQ independente do retorno",style="Title.TLabel").pack(anchor="w")
        sliders=[]
        def change(_=None):
            if len(sliders)==5:slot.update(eq=[v.get() for v in sliders])
        for freq,g in zip(FREQ,slot.eq):
            r=ttk.Frame(f);r.pack(fill="x");ttk.Label(r,text=f"{freq} Hz",width=10).pack(side="left")
            sc=tk.Scale(r,from_=-12,to=12,resolution=1,orient="horizontal",length=300,bg="#000000",fg="#e8eff8",troughcolor="#34465b",highlightthickness=0,command=change);sc.set(g);sc.pack(side="left",fill="x",expand=True);sliders.append(sc)
        ttk.Button(f,text="Zerar EQ",command=lambda:[sc.set(0) for sc in sliders]).pack(pady=10)
    def pair(self,slot):
        if not self.hub:messagebox.showinfo("Pareamento","Inicie a transmissão ou o teste com sinal baixo.");return
        win=tk.Toplevel(self.root);win.title("Pareamento — "+slot.name);win.geometry("560x720")
        win.configure(bg="#000000");f=ttk.Frame(win,padding=15);f.pack(fill="both",expand=True)
        ttk.Label(f,text=slot.name,style="Title.TLabel").pack(anchor="w")
        ips=ip_addresses();ip=tk.StringVar(value=ips[0]);ttk.Label(f,text="Endereço da rede local").pack(anchor="w")
        cb=ttk.Combobox(f,textvariable=ip,values=ips,state="readonly");cb.pack(fill="x")
        link=tk.StringVar();url=tk.Entry(f,textvariable=link,readonlybackground="#e8eff8",state="readonly");url.pack(fill="x",pady=8)
        qr=tk.Label(f,bg="white");qr.pack(pady=5)
        native=tk.StringVar()
        def update(_=None):
            link.set(f"http://{ip.get()}:{self.hub.http_port}/?join={slot.token}" if self.hub else "")
            native.set(f"IP: {ip.get()}\nPIN: {slot.pin}")
            try:
                import qrcode
                from PIL import ImageTk,Image
                im=qrcode.make(link.get(),box_size=5,border=4).convert("RGB")
                qr.image=ImageTk.PhotoImage(im);qr.configure(image=qr.image,text="")
            except Exception:qr.configure(text="QR indisponível. Use o endereço acima.",image="")
        cb.bind("<<ComboboxSelected>>",update);update()
        ttk.Button(f,text="Copiar endereço",command=lambda:(win.clipboard_clear(),win.clipboard_append(link.get()))).pack()
        ttk.Label(f,text="NO APLICATIVO ANDROID, DIGITE:").pack(pady=(8,0))
        ttk.Label(f,textvariable=native,font=("Segoe UI",26,"bold"),justify="center").pack(pady=4)
        def unpair():
            if not messagebox.askyesno("Desparear","Desconectar e invalidar o link e o PIN deste retorno?",parent=win):return
            self.hub.kick(slot);apply_pairing(self.slots,reset=self.slots.index(slot));win.destroy();self.pair(slot)
        ttk.Button(f,text="Desparear (novo usuário)",command=unpair).pack()
    def tips(self):
        messagebox.showinfo("Diagnóstico","A latência do driver é uma informação reportada; RTT é ida e volta da rede. Nenhuma delas mede o atraso físico completo.\n\nTeste 48 kHz: buffer 96 ou 128; se houver cortes, 192/256. Use WASAPI exclusivo ou ASIO se disponíveis. PC por cabo, Wi-Fi dedicado 5 GHz, fone com fio. Compare interface externa e USB direto com o mesmo celular. Use medir_latencia.py para gravar referência e retorno.")
    def refresh(self):
        self.devices={}
        try:
            apis=sd.query_hostapis()
            for i,d in enumerate(sd.query_devices()):
                if d["max_input_channels"]>0:
                    label=f'{i}: {d["name"]} [{apis[d["hostapi"]]["name"]}]'
                    self.devices[label]=i
            self.dev["values"]=list(self.devices)
            if self.devices: self.dev.current(0)
            self.layout()
        except Exception as e: messagebox.showerror("Áudio",str(e))
        if sys.platform=="win32":
            self.devices={DIRETO:-1,**self.devices}
            self.dev["values"]=list(self.devices);self.dev.current(0);self.layout()
    def start(self,demo):
        if self.hub:return
        try:
            split=demo or (self.split.get() and self.channels()==2)
            for s in self.slots:s.split=split
            self.hub=Hub(slots=self.slots); self.hub.start()
            if demo:
                self.tone_stop=threading.Event()
                threading.Thread(target=self.demo,args=(self.tone_stop,self.hub),daemon=True).start()
            else:
                idx=self.devices[self.dev.get()]; ch=self.channels()
                direct=self.dev.get()==DIRETO
                d={"max_input_channels":2,"hostapi":None} if direct else sd.query_devices(idx); api="WASAPI direto" if direct else sd.query_hostapis(d["hostapi"])["name"]
                if d["max_input_channels"]<ch: raise ValueError("A entrada não tem dois canais; use modo mono.")
                extras=sd.WasapiSettings(exclusive=True) if self.excl.get() and "WASAPI" in api and not direct else None
                hub=self.hub
                def callback(indata,frames,time_info,status):
                    if status: hub.capture_flags+=1
                    g=self.gain
                    if g!=1: indata=np.clip(np.frombuffer(indata,dtype="<i2")*g,-32768,32767).astype("<i2").tobytes()
                    rec=self.rec
                    if rec is not None: rec[1].append(bytes(indata))
                    hub.submit(indata,ch)
                if direct: self.stream=Loopback(callback); ch=self.stream.channels
                else: self.stream=sd.RawInputStream(device=idx,channels=ch,samplerate=RATE,dtype="int16",blocksize=int(self.buf.get()),latency="low",extra_settings=extras,callback=callback)
                self.stream.start()
            ips=ip_addresses(); self.info.configure(text="  |  ".join([f"http://{ip}:8765" for ip in ips])+"   •   Escolha um retorno para parear")
            if demo:self.diag.configure(text="Sinal artificial • sem driver de captura")
            else:
                ms=float(self.stream.latency)*1000
                grade="Baixa" if ms<=5 else "Moderada" if ms<=15 else "Elevada"
                self.diag.configure(text=f"Driver {api} • buffer {self.buf.get()} amostras • captura reportada: {ms:.1f} ms ({grade}) • não é atraso total")
            self.start_btn.configure(state="disabled"); self.demo_btn.configure(state="disabled"); self.stop_btn.configure(state="normal")
        except Exception as e: self.stop(); messagebox.showerror("Não foi possível iniciar",str(e))
    def demo(self,stop,hub):
        n=0; deadline=time.perf_counter()
        while not stop.is_set():
            # Sinais de teste não musicais, volume baixo (-30 dBFS), em intervalos.
            vals=array.array('h')
            for i in range(240):
                t=(n+i)/RATE; v=1000 if t%1<.12 else 0
                vals.extend((int(v*math.sin(2*math.pi*430*t)),int(v*math.sin(2*math.pi*710*t))))
            hub.submit(vals.tobytes()); n+=240
            deadline+=.005; stop.wait(max(0,deadline-time.perf_counter()))
            if time.perf_counter()-deadline>.05: deadline=time.perf_counter()
    def tick(self):
        users=0;rtts=[]
        for strip in self.widgets:
            slot=strip.slot;peers=self.hub.slot_status(slot) if self.hub else []
            level=0;state=(False,"Desconectado","Toque aqui para parear")
            if peers:
                n,kind,rtt,q,cuts=peers[0];users+=1
                if rtt is not None:rtts.append(rtt)
                db=20*math.log10(max(1,slot.peak)/32768);level=max(0,min(1,(db+48)/48))
                state=(True,"Conectado",f"{kind} • RTT {rtt:.0f} ms" if rtt is not None else kind)
            strip.refresh(state,level)
        peak=max((w.slot.peak for w in self.widgets if self.hub and self.hub.slot_status(w.slot)),default=0)
        self.master.refresh(max(0,min(1,(20*math.log10(max(1,peak)/32768)+48)/48)))
        self.short.configure(text=f"Descartes: {self.hub.drops}  •  Avisos: {self.hub.capture_flags}" if self.hub else "Servidor parado")
        ip=ip_addresses()[0] if self.hub else "—"
        self.header.show([("Servidor ONLINE" if self.hub else "Servidor OFFLINE",f"IP: {ip}  •  Porta 8765",GREEN if self.hub else DIM),
            ("Áudio 48 kHz / 16 bits",f"Buffer: {self.buf.get()} amostras",INK),
            (f"Usuários: {users} / {len(self.widgets)}",f"RTT médio: {sum(rtts)/len(rtts):.0f} ms" if rtts else "RTT médio: —",INK)])
        if self.hub:self.stats.configure(text=f"Captura: {self.hub.audio.qsize()} blocos em fila | descartes {self.hub.drops} | avisos do driver {self.hub.capture_flags}")
        self.root.after(120,self.tick)
    def stop(self):
        if self.tone_stop:self.tone_stop.set();self.tone_stop=None
        if self.stream:
            try:self.stream.stop();self.stream.close()
            except Exception:pass
            self.stream=None
        if self.hub:self.hub.stop();self.hub=None
        # Tokens different on every restart, while mixer configuration remains.
        self.slots=apply_pairing(new_slots([s.data() for s in self.slots]));self.draw_channels()
        self.info.configure(text="Servidor parado");self.diag.configure(text="Diagnóstico: servidor parado");self.start_btn.configure(state="normal");self.demo_btn.configure(state="normal");self.stop_btn.configure(state="disabled")
    def close(self): self.stop(); self.root.destroy()

if __name__=="__main__":
    root=tk.Tk(); App(root); root.mainloop()
