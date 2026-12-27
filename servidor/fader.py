"""Fader vertical estreito com escala em dB, no estilo de mesa de som."""
import math
import tkinter as tk

class Fader(tk.Canvas):
    H,TOP,BOT=200,24,182
    def __init__(self,parent,value=0,title="",color="#00c8f0",command=None):
        super().__init__(parent,width=46,height=self.H,bg="#151c24",highlightthickness=0,cursor="sb_v_double_arrow")
        self.value,self.title,self.color,self.command=int(value),title,color,command
        for ev in ("<Button-1>","<B1-Motion>"):self.bind(ev,self._drag)
        self.bind("<Configure>",lambda e:self.draw())
        self.draw()
    def _bottom(self):
        h=self.winfo_height()
        return (h if h>60 else self.H)-18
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
        self.create_text(23,9,text=self.title,fill="#e8eff8",font=("Segoe UI",8,"bold"))
        for v,t in ((100,"0"),(63,"-4"),(40,"-8"),(22,"-13"),(6,"-24")):
            self.create_line(12,self.y(v),34,self.y(v),fill="#4a5d75")
            self.create_text(6,self.y(v),text=t,fill="#a4b3c8",font=("Segoe UI",6))
        self.create_rectangle(27,self.TOP,31,self._bottom(),fill="#0b121b",outline="")
        y=self.y(self.value)
        self.create_rectangle(17,y-14,42,y+14,fill="#cfd8e3",outline="#0b121b",width=2)
        for d in (-9,-5,5,9):self.create_line(20,y+d,39,y+d,fill="#8796aa")
        self.create_line(18,y,41,y,fill=self.color,width=3)
        db=20*math.log10(self.value/100) if self.value else None
        self.create_text(23,self._bottom()+10,text="-∞" if db is None else f"{db:.0f} dB",fill=self.color,font=("Segoe UI",8))
