"""Estima o atraso entre canais de um WAV estéreo PCM16 contendo pulsos isolados.
Uso: python medir_latencia.py gravacao.wav
Canal esquerdo: referência direta. Direito: retorno do telefone.
Não mede latência sem gravação física simultânea.
"""
import array, math, statistics, sys, wave

def edges(samples,rate):
    peak=max(map(abs,samples),default=0)
    if peak<100: raise ValueError("Sinal demasiado baixo; confira a gravação.")
    threshold=max(100,peak*.30)
    events=[]; last=-rate
    for i,v in enumerate(samples):
        if abs(v)>=threshold and i-last>=rate*.20:
            events.append(i);last=i
    return events

def measure(path,max_ms=250):
    with wave.open(path,"rb") as w:
        if w.getnchannels()!=2 or w.getsampwidth()!=2 or w.getcomptype()!="NONE":
            raise ValueError("Exporte WAV estéreo PCM 16 bits sem compressão.")
        rate=w.getframerate(); data=array.array("h");data.frombytes(w.readframes(w.getnframes()))
    if sys.byteorder!="little":data.byteswap()
    a=edges(data[0::2],rate);b=edges(data[1::2],rate)
    results=[];seen=set()
    for x in a:
        candidates=[(y-x,i) for i,y in enumerate(b) if i not in seen and 0<=y-x<=max_ms*rate/1000]
        if candidates:
            delta,i=min(candidates);seen.add(i);results.append(1000*delta/rate)
    if len(results)<3:raise ValueError("Menos de 3 pulsos pareados; grave pelo menos 10 pulsos curtos espaçados de 1 s.")
    results.sort();return {"pulsos":len(results),"mediana_ms":round(statistics.median(results),2),"min_ms":round(min(results),2),"max_ms":round(max(results),2),"p95_ms":round(results[math.ceil(.95*len(results))-1],2)}

if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("Uso: python medir_latencia.py gravacao.wav")
    try:
        for k,v in measure(sys.argv[1]).items():print(f"{k}: {v}")
    except (ValueError,OSError,wave.Error) as e:raise SystemExit(str(e))
