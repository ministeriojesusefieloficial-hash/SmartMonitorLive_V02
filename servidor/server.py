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
from fader import Fader
from loopback import Loopback,NAME as DIRETO
from marca import LOGO,ICONE
from engine import Hub,RATE,ROUTES
from mixer import new_slots,load_scenes,save_scenes,grade_rtt,apply_pairing,load_users,set_user,FREQ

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
        self.root=root; self.root.title("StageReturn Pro"); self.root.geometry("1280x700");self.root.minsize(900,600)
        self.hub=None; self.stream=None; self.tone_stop=None; self.devices={}
        self.scenes=load_scenes(); self.scene=tk.StringVar(value=next(iter(self.scenes))); self.slots=apply_pairing(new_slots(self.scenes[self.scene.get()]));self.widgets=[]
        self.root.configure(bg="#000000")
        style=ttk.Style(); style.theme_use("clam")
        style.configure("TFrame",background="#000000");style.configure("TLabel",background="#000000",foreground="#e8eff8",font=("Segoe UI",10))
        style.configure("Title.TLabel",font=("Segoe UI",22,"bold"),foreground="#58ddcc")
        style.configure("TCheckbutton",background="#000000",foreground="#e8eff8")
        style.configure("TButton",padding=6);style.configure("TCombobox",padding=3)
        f=ttk.Frame(root,padding=17);f.pack(fill="both",expand=True)
        self.logo=tk.PhotoImage(data=LOGO);self.icon=tk.PhotoImage(data=ICONE);self.root.iconphoto(True,self.icon)
        tk.Label(f,image=self.logo,bg="#000000",bd=0).pack(anchor="w")
        body=ttk.Frame(f);body.pack(fill="both",expand=True,pady=(6,0))
        self.mixer=ttk.Frame(body);self.mixer.pack(side="left",fill="y")
        side=ttk.Frame(body,padding=(16,0));side.pack(side="left",fill="both",expand=True)
        def title(t):ttk.Label(side,text=t,foreground="#00c8f0",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(10,3))
        def line():
            r=ttk.Frame(side);r.pack(fill="x",pady=2);return r
        title("ENTRADA DE ÁUDIO")
        self.dev=ttk.Combobox(side,state="readonly",width=36);self.dev.pack(fill="x")
        r=line();ttk.Button(r,text="Atualizar",command=self.refresh).pack(side="left")
        ttk.Label(r,text="  Buffer ").pack(side="left")
        self.buf=ttk.Combobox(r,state="readonly",values=[0,64,96,128,192,256,512],width=6);self.buf.set("256");self.buf.pack(side="left")
        self.excl=tk.BooleanVar(value=False);ttk.Checkbutton(side,text="WASAPI exclusivo",variable=self.excl).pack(anchor="w")
        r=line()
        self.mono=tk.BooleanVar(value=False);ttk.Checkbutton(r,text="Mono",variable=self.mono,command=self.layout).pack(side="left")
        self.split=tk.BooleanVar(value=True);ttk.Checkbutton(r,text="Separar canais 1/2",variable=self.split,command=self.layout).pack(side="left",padx=10)
        self.dev.bind("<<ComboboxSelected>>",lambda e:self.layout())
        self.gain=1.0
        tk.Scale(side,from_=0,to=18,orient="horizontal",label="Ganho de entrada (dB)",bg="#000000",fg="#e8eff8",troughcolor="#2a3340",highlightthickness=0,command=lambda v:setattr(self,"gain",10**(float(v)/20))).pack(fill="x",pady=4)
        title("TRANSMISSÃO")
        r=line()
        self.start_btn=ttk.Button(r,text="Iniciar",command=lambda:self.start(False));self.start_btn.pack(side="left")
        self.demo_btn=ttk.Button(r,text="Teste",command=lambda:self.start(True));self.demo_btn.pack(side="left",padx=6)
        self.stop_btn=ttk.Button(r,text="Parar",command=self.stop,state="disabled");self.stop_btn.pack(side="left")
        self.info=ttk.Label(side,text="Servidor parado",wraplength=300);self.info.pack(anchor="w",pady=3)
        self.diag=ttk.Label(side,text="Escolha uma entrada ou o teste.",wraplength=300);self.diag.pack(anchor="w")
        title("CENAS")
        self.scene_box=ttk.Combobox(side,textvariable=self.scene,values=list(self.scenes),width=22);self.scene_box.pack(anchor="w")
        r=line();ttk.Button(r,text="Salvar",command=self.save_scene).pack(side="left")
        ttk.Button(r,text="Carregar",command=self.load_scene).pack(side="left",padx=6)
        ttk.Button(side,text="Diagnóstico / dicas",command=self.tips).pack(anchor="w",pady=8)
        self.rec=None
        self.rec_btn=ttk.Button(side,text="Gravar 20 s",command=self.record);self.rec_btn.pack(anchor="w")
        self.draw_channels()
        self.stats=ttk.Label(side,text="Use fone com fio.",wraplength=300);self.stats.pack(anchor="w",pady=6)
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
    def sync_faders(self):
        for sc,slot,key in self.faders:
            if sc.get()!=getattr(slot,key):sc.set(getattr(slot,key))
        self.after_id=self.faders[0][0].after(500,self.sync_faders) if self.faders else None
    def draw_channels(self):
        if getattr(self,"after_id",None):self.faders[0][0].after_cancel(self.after_id);self.after_id=None
        self.faders=[]
        split=self.split.get() and self.channels()==2
        for w in self.mixer.winfo_children():w.destroy()
        self.widgets=[]
        for i,s in enumerate(self.slots):
            card=tk.Frame(self.mixer,bg="#10141b",highlightthickness=1,highlightbackground="#34465b",padx=5,pady=6)
            card.grid(row=0,column=i,sticky="nsew",padx=2);self.mixer.rowconfigure(0,weight=1)
            name=tk.StringVar(value=s.name);entry=tk.Entry(card,textvariable=name,bg="#000000",fg="#e8eff8",insertbackground="#e8eff8",relief="flat",justify="center",width=11);entry.pack(fill="x",pady=(0,6))
            name.trace_add("write",lambda *_,slot=s,var=name:slot.update(name=var.get()))
            pair=tk.Button(card,text="○ Desconectado",bg="#34465b",fg="#e8eff8",activebackground="#416078",relief="flat",command=lambda slot=s:self.pair(slot));pair.pack(fill="x",pady=3)
            route=ttk.Combobox(card,state="readonly",values=ROUTES,width=11);route.set(ROUTES[s.route]);route.pack(fill="x",pady=5);route.bind("<<ComboboxSelected>>",lambda e,slot=s,r=route:slot.update(route=ROUTES.index(r.get())))
            s.split=split
            center=tk.Frame(card,bg="#10141b");center.pack(fill="both",expand=True,pady=6)
            meter=tk.Canvas(center,bg="#000000",width=10,height=200,highlightthickness=0);meter.pack(side="left",fill="y",padx=(0,3))
            for key,txt,cor in (("vol_a","INST","#ffb65c"),("vol_b","VOZ","#c48cff")) if split else ():
                sc=Fader(center,getattr(s,key),txt,cor,width=46,command=lambda v,slot=s,k=key:slot.update(**{k:v}));sc.pack(side="left",fill="y",expand=True);self.faders.append((sc,s,key))
                if len(self.faders)==1:self.after_id=sc.after(500,self.sync_faders)
            Fader(center,s.volume,"MASTER",width=46 if split else 62,command=lambda v,slot=s:slot.update(volume=v)).pack(side="left",fill="y",expand=True)
            pct=tk.Label(card,text=f"{s.volume}%",bg="#10141b",fg="#58ddcc",font=("Segoe UI",14,"bold"));pct.pack()
            btn=tk.Button(card,text="MUDO",bg="#913e4b" if s.mute else "#34465b",fg="white",relief="flat");btn.configure(command=lambda slot=s,b=btn:(slot.update(mute=not slot.mute),b.configure(bg="#913e4b" if slot.mute else "#34465b")));btn.pack(fill="x",pady=3)
            ttk.Button(card,text="EQ",width=6,command=lambda slot=s:self.equalizer(slot)).pack(fill="x",pady=3)
            status=tk.Label(card,text="Sem medição",bg="#10141b",fg="#a4b3c8",font=("Segoe UI",9),wraplength=100,justify="center");status.pack(pady=5)
            self.widgets.append((s,pair,meter,pct,status))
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
        for slot,btn,meter,pct,status in self.widgets:
            peers=self.hub.slot_status(slot) if self.hub else []
            btn.configure(text="● Conectado" if peers else "○ Desconectado",bg="#16735f" if peers else "#34465b")
            pct.configure(text=f"{slot.volume}%")
            meter.delete("all");h=max(1,meter.winfo_height());w=max(1,meter.winfo_width())
            p=slot.peak if peers else 0;db=20*math.log10(max(1,p)/32768);level=max(0,min(1,(db+60)/60))
            meter.create_rectangle(1,h*(1-level),w-1,h,fill="#58ddcc" if level<.90 else "#ffb65c",outline="")
            if peers:
                n,kind,rtt,q,cuts=peers[0]
                label=f"{kind} • {grade_rtt(rtt)}"
                if rtt is not None:label+=f" {rtt:.1f} ms RTT"
                if q is not None:label+=f"\nFila {q:.0f} ms • cortes {cuts}"
                status.configure(text=label)
            else:status.configure(text="Sem conexão")
        if self.hub:self.stats.configure(text=f"Captura: {self.hub.audio.qsize()} blocos em fila | descartes {self.hub.drops} | avisos do driver {self.hub.capture_flags} • RTT ≠ atraso real")
        self.root.after(350,self.tick)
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
