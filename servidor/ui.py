"""Componentes gráficos do StageReturn Pro (imagens suavizadas com Pillow sobre Canvas)."""
import math, tkinter as tk
from PIL import Image,ImageDraw,ImageTk
BG,CARD,LINE,INK,DIM,CY,BLUE,GREEN="#000000","#0c121b","#1c3a55","#f5f7fa","#8fa0b5","#00c8f0","#006bff","#22c55e"
_cache={}
def F(px,bold=False):return ("Segoe UI",-px,"bold" if bold else "normal")

def image(kind,w,h,arg=None):
    key=(kind,w,h,arg)
    if key in _cache:return _cache[key]
    k=4;W,H=w*k,h*k;im=Image.new("RGBA",(W,H));d=ImageDraw.Draw(im)
    def grad(box,stops,radius):
        x0,y0,x1,y1=box;g=Image.new("RGBA",(x1-x0,y1-y0));gd=ImageDraw.Draw(g);n=len(stops)-1
        for y in range(y1-y0):
            t=y/max(1,y1-y0-1)*n;i=min(n-1,int(t));a,b=stops[i],stops[i+1]
            gd.line((0,y,x1-x0,y),fill=tuple(int(a[c]+(b[c]-a[c])*(t-i)) for c in range(3)))
        m=Image.new("L",g.size);ImageDraw.Draw(m).rounded_rectangle((0,0,g.width-1,g.height-1),radius,fill=255)
        im.paste(g,(x0,y0),m)
    if kind=="knob":
        d.rounded_rectangle((k,4*k,W-k,H-1),7*k,fill=(0,0,0,150))
        grad((0,0,W-2*k,H-4*k),[(250,252,255),(150,162,178),(228,233,240),(96,108,126)],7*k)
        for dy in (-13,-9,-5,5,9,13):
            y=(H-4*k)//2+dy*k*h//42;d.line((4*k,y,W-6*k,y),fill=(70,80,96,255),width=k);d.line((4*k,y+k,W-6*k,y+k),fill=(255,255,255,200),width=k)
        d.rectangle((2*k,(H-4*k)//2-2*k,W-4*k,(H-4*k)//2+2*k),fill=(0,215,255,255))
    elif kind=="button":
        on={"blue":[(20,120,255),(0,60,150)],"red":[(235,70,70),(130,25,30)],"green":[(40,190,95),(14,100,48)]}.get(arg,[(38,48,62),(14,19,27)])
        grad((0,0,W,H),on,7*k);d.rounded_rectangle((0,0,W-1,H-1),7*k,outline=(0,170,230,255) if arg else (52,72,96,255),width=k)
    elif kind=="panel":
        grad((0,0,W,H),[(17,27,40),(8,12,19),(10,16,25)],10*k);d.rounded_rectangle((0,0,W-1,H-1),10*k,outline=(0,130,210,255),width=2*k)
        if arg=="head":
            grad((3*k,3*k,W-3*k,44*k),[(14,62,104),(10,28,46)],8*k);d.line((8*k,45*k,W-8*k,45*k),fill=(0,200,240,255),width=k)
    elif kind=="icon":
        c=(0,200,240,255);s=W/32;lw=int(2.6*s)
        L=lambda *p:d.line([v*s for v in p],fill=c,width=lw,joint="curve")
        R=lambda *p,**o:d.rounded_rectangle([v*s for v in p],3*s,outline=c,width=lw,**o)
        E=lambda *p:d.ellipse([v*s for v in p],outline=c,width=lw)
        if arg<2:E(15,2,28,15);L(18,13,5,28);L(16,10,20,14)
        elif arg==2:R(2,8,30,24);[L(x,9,x,18) for x in (9,16,23)]
        elif arg==3:E(8,13,24,29);E(2,5,13,12);E(19,5,30,12);L(8,12,11,17);L(24,12,21,17)
        else:E(3,17,17,30);E(10,13,21,24);L(16,17,28,4);L(25,3,30,8)
    _cache[key]=ImageTk.PhotoImage(im.resize((w,h),Image.LANCZOS));return _cache[key]

def scale(c,x,y):
    for v,t in ((100,"0"),(63,"-4"),(40,"-8"),(22,"-13"),(12,"-18"),(6,"-24"),(0,"-∞")):
        c.create_text(x,y(v),text=t,fill=INK,font=F(11));c.create_line(x+12,y(v),x+19,y(v),fill="#5b7390")
def track(c,x,top,bot):
    c.create_rectangle(x-7,top-12,x+7,bot+12,fill="#010306",outline="#3b5777",width=2)

class MasterStrip(tk.Canvas):
    """Master geral: nível e mudo de todos os retornos, com trava contra toque acidental."""
    def __init__(self,parent,slot_class):
        super().__init__(parent,width=290,height=232,bg=BG,highlightthickness=0);self.S=slot_class;self.locked=False;self.level=0
        self.bind("<Configure>",lambda e:self.build());self.bind("<Button-1>",self.press);self.bind("<B1-Motion>",self.move)
    def y(self,v):return self.bot-(self.bot-self.top)*v/100
    def build(self):
        self.delete("all");w,h=self.winfo_width(),self.winfo_height();self.w,self.h,self.top,self.bot=w,h,62,h-52
        self.create_image(0,0,image=image("panel",w,h,"head"),anchor="nw");self.create_text(16,23,text="MASTER GERAL",anchor="w",fill=INK,font=F(16,True))
        step=(self.bot-self.top)/18
        self.leds=[self.create_rectangle(x,self.bot-(i+1)*step+2,x+14,self.bot-i*step,outline="",fill="#17202c") for x in (30,52) for i in range(18)]
        scale(self,100,self.y);track(self,w*7//10,self.top,self.bot)
        self.create_image(w*7//10,0,image=image("knob",44,48),tags="knob")
        self.create_text(w-34,(self.top+self.bot)//2,tags="pct",fill=CY,font=F(18,True))
        for x,tag in ((10,"mute"),(w//2+5,"lock")):
            self.create_image(x,h-40,image=image("button",w//2-15,32),anchor="nw",tags=(tag,tag+"bg"));self.create_text(x+(w//2-15)//2,h-24,tags=(tag,tag+"t"),fill=INK,font=F(12,True))
        self.refresh(self.level)
    def refresh(self,level):
        self.level=level
        if not hasattr(self,"leds"):return
        v=round(self.S.master*100);self.coords("knob",self.w*7//10,self.y(v));self.itemconfig("pct",text=f"{v}%")
        for n,led in enumerate(self.leds):
            i=n%18;self.itemconfig(led,fill=("#ef4444" if i>=16 else "#facc15" if i>=12 else GREEN) if i<level*18 else "#17202c")
        for tag,on,text,tone in (("mute",self.S.master_mute,"MUDO","red"),("lock",self.locked,"TRAVADO" if self.locked else "TRAVAR","blue")):
            self.itemconfig(tag+"t",text=text);self.itemconfig(tag+"bg",image=image("button",self.w//2-15,32,tone if on else None))
    def press(self,e):
        self.grab=None
        if e.y>=self.h-40:
            if e.x>self.w/2:self.locked=not self.locked
            elif not self.locked:self.S.master_mute=not self.S.master_mute
        elif not self.locked and abs(e.x-self.w*7//10)<=28 and abs(e.y-self.y(self.S.master*100))<=28:self.grab=e.y-self.y(self.S.master*100)
        self.refresh(self.level)
    def move(self,e):
        if self.grab is None:return
        self.S.master=min(1,max(0,(self.bot-(e.y-self.grab))/(self.bot-self.top)));self.refresh(self.level)

def section(parent,title):
    f=tk.Frame(parent,bg="#0b121c",highlightthickness=1,highlightbackground="#0a78b4",padx=10,pady=6);f.pack(fill="x",pady=(6,0))
    tk.Label(f,text=title,bg="#0b121c",fg=CY,font=F(12,True)).pack(anchor="w");return f

class CustomButton(tk.Canvas):
    def __init__(self,parent,text="",command=None,w=110,h=38,tone=None,bg=BG):
        super().__init__(parent,width=w,height=h,bg=bg,highlightthickness=0,cursor="hand2")
        self.w,self.h,self.text,self.tone,self.command,self.on=w,h,text,tone,command,True
        self.bind("<ButtonRelease-1>",lambda e:self.on and self.command and self.command());self.paint()
    def paint(self):
        self.delete("all");self.create_image(0,0,image=image("button",self.w,self.h,self.tone),anchor="nw")
        self.create_text(self.w//2,self.h//2,text=self.text,fill=INK if self.on else "#4b5a6e",font=F(13,True))
    def configure(self,**kw):
        if "state" in kw:self.on=kw.pop("state")!="disabled"
        if "text" in kw:self.text=kw.pop("text")
        if "tone" in kw:self.tone=kw.pop("tone")
        if kw:super().configure(**kw)
        self.paint()

class Toggle(CustomButton):
    def __init__(self,parent,text,var,command=None):
        def flip():var.set(not var.get());self.configure(tone="blue" if var.get() else None);command and command()
        super().__init__(parent,text,flip,w=300,h=34,tone="blue" if var.get() else None)

class StatusHeader(tk.Canvas):
    def __init__(self,parent,logo):
        super().__init__(parent,height=84,bg=BG,highlightthickness=0);self.logo=logo;self.data=None
        self.bind("<Configure>",lambda e:self.show(self.data,True))
    def show(self,data,force=False):
        if data is None or (data==self.data and not force):return
        self.data=data;self.delete("all");w=max(900,self.winfo_width());self.create_image(4,40,image=self.logo,anchor="w")
        self.create_line(0,82,w,82,fill=BLUE,width=2)
        step=(w-290)/3
        for i,(title,value,color) in enumerate(data):
            x=290+i*step;self.create_line(x-18,16,x-18,66,fill=LINE)
            self.create_text(x,28,text=title,anchor="w",fill=color,font=F(16,True))
            self.create_text(x,56,text=value,anchor="w",fill=DIM,font=F(13))

class ChannelStrip(tk.Canvas):
    """Um retorno: nome, conexão, fonte, fader(es) com medidor, mudo e EQ."""
    def __init__(self,parent,index,slot,split,route,pair,eq):
        super().__init__(parent,width=150,height=430,bg=BG,highlightthickness=0)
        self.index,self.slot,self.pair,self.eq,self.route,self.drag=index,slot,pair,eq,route,None
        self.keys=[("vol_a","INST"),("vol_b","VOZ"),("volume","MASTER")] if split else [("volume","MASTER")]
        self.name=tk.StringVar(value=slot.name);self.name.trace_add("write",lambda *_:slot.update(name=self.name.get()))
        self.entry=tk.Entry(self,textvariable=self.name,bg="#0e3354",fg=INK,insertbackground=INK,relief="flat",justify="center",font=F(15,True))
        self.state=(False,"Desconectado","")
        self.bind("<Configure>",lambda e:self.build());self.bind("<Button-1>",self.press);self.bind("<B1-Motion>",self.move)
        self.bind("<ButtonRelease-1>",lambda e:setattr(self,"drag",None))
    def build(self):
        self.delete("all");w,h=self.winfo_width(),self.winfo_height();self.w,self.h=w,h
        self.create_image(0,0,image=image("panel",w,h,"head"),anchor="nw")
        self.create_image(8,9,image=image("icon",28,28,min(self.index,4)),anchor="nw")
        self.create_window(40,23,window=self.entry,anchor="w",width=w-48,height=28)
        self.create_text(w//2,59,tags="conn",font=F(13,True));self.create_text(w//2,79,tags="info",fill=DIM,font=F(11))
        self.create_line(10,93,w-10,93,fill=LINE)
        self.top,self.bot=122,h-118;cx=int(w*.72);self.cols=[cx]
        mx=int(w*.14);step=(self.bot-self.top)/24
        self.leds=[self.create_rectangle(mx,self.bot-(i+1)*step+2,mx+17,self.bot-i*step,outline="",fill="#17202c") for i in range(24)]
        scale(self,int(w*.47),self.y);track(self,cx,self.top,self.bot)
        self.create_line(cx,self.bot,cx,self.bot,fill=CY,width=6,tags="fill0")
        self.create_image(cx,self.bot,image=image("knob",46,66),tags="knob0")
        self.create_image(10,h-99,image=image("panel",w-20,40),anchor="nw");self.create_text(w//2,h-79,tags="pct0",fill=CY,font=F(22,True))
        bw=(w-22)//2
        self.create_image(8,h-48,image=image("button",bw,38),anchor="nw",tags=("mute","mbg"));self.create_text(8+bw//2,h-29,text="MUDO",fill=INK,font=F(12,True),tags="mute")
        self.create_image(w-8-bw,h-48,image=image("button",bw,38),anchor="nw",tags="eq");self.create_text(w-8-bw//2,h-29,text="EQ",fill=INK,font=F(12,True),tags="eq")
        self.bw=bw;self.refresh()
    def y(self,v):return self.bot-(self.bot-self.top)*v/100
    def refresh(self,state=None,level=0):
        if state:self.state=state
        if not hasattr(self,"leds"):return
        on,label,info=self.state;color=GREEN if on else "#64748b";label="●  "+label
        self.itemconfig("conn",text=label,fill=color);self.itemconfig("info",text=info)
        for i,(key,_) in enumerate(self.keys):
            v=getattr(self.slot,key);y=self.y(v);cx=self.cols[i]
            self.coords(f"knob{i}",cx,y);self.coords(f"fill{i}",cx,y,cx,self.bot+10);self.itemconfig(f"pct{i}",text=f"{v}%")
        for i,led in enumerate(self.leds):
            lit=i<level*24;self.itemconfig(led,fill=("#ef4444" if i>=22 else "#facc15" if i>=16 else GREEN) if lit else "#17202c")
        self.itemconfig("mbg",image=image("button",self.bw,38,"red" if self.slot.mute else None))
    def press(self,e):
        if 48<=e.y<=90:return self.pair(self.slot)
        if e.y>=self.h-48:
            if e.x<self.w/2:self.slot.update(mute=not self.slot.mute);return self.refresh()
            return self.eq(self.slot)
        for i,cx in enumerate(self.cols):
            y=self.y(getattr(self.slot,self.keys[i][0]))
            if abs(e.x-cx)<=22 and abs(e.y-y)<=32:self.drag=(i,e.y-y)
    def move(self,e):
        if not self.drag:return
        i,off=self.drag;v=round(100*(self.bot-(e.y-off))/(self.bot-self.top))
        self.slot.update(**{self.keys[i][0]:min(100,max(0,v))});self.refresh()
