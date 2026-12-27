"""Fader vertical estreito com escala em dB, no estilo de mesa de som."""
import math
import tkinter as tk

class Fader(tk.Canvas):
    H,TOP,BOT=300,46,260
    def __init__(self,parent,value=0,title="",color="#00c8f0",command=None,width=56):
        super().__init__(parent,width=width,height=self.H,bg="#10141b",highlightthickness=0,cursor="sb_v_double_arrow")
        self.value,self.title,self.color,self.command=int(value),title,color,command
        for ev in ("<Button-1>","<B1-Motion>"):self.bind(ev,self._drag)
        self.bind("<Configure>",lambda e:self.draw())
        self.draw()
    def _bottom(self):
        h=self.winfo_height()
        return (h if h>100 else self.H)-42
    def y(self,v):return self._bottom()-(self._bottom()-self.TOP)*v/100
    def _drag(self,e):
        v=round(100*(self._bottom()-e.y)/(self._bottom()-self.TOP))
        self.set(v)
        if self.command:self.command(self.value)
    def get(self):return self.value
    def set(self,v):
        self.value=min(100,max(0,int(v)));self.draw()
    def draw(self):
        self.delete("all")
        w=int(self["width"]);c=w//2+5;b=self._bottom()
        self.create_text(w//2,9,text=self.title,fill="#e8eff8",font=("Segoe UI",8,"bold"))
        for v,t in ((100,"0"),(63,"-4"),(40,"-8"),(22,"-13"),(6,"-24")):
            self.create_line(12,self.y(v),w-4,self.y(v),fill="#2a3340")
            self.create_text(6,self.y(v),text=t,fill="#a4b3c8",font=("Segoe UI",6))
        self.create_rectangle(c-3,self.TOP,c+3,b,fill="#1c2430",outline="")
        y=self.y(self.value);self.create_rectangle(c-3,y,c+3,b,fill=self.color,outline="")
        h=min(17,w//3)
        self.create_rectangle(c-h,y-24,c+h,y+24,fill="#cfd8e3",outline="#5c6b7e",width=2)
        for d in (-16,-10,10,16):self.create_line(c-h+4,y+d,c+h-4,y+d,fill="#8796aa")
        self.create_line(c-h+1,y,c+h-1,y,fill=self.color,width=4)
        db=20*math.log10(self.value/100) if self.value else None
        self.create_text(w//2,b+28,text="-∞" if db is None else f"{db:.0f} dB",fill=self.color,font=("Segoe UI",8))
