"""Captura direta do som do computador (WASAPI loopback), sem a Mixagem estéreo."""
import numpy as np
NAME="Som do computador (captura direta)"

class Loopback:
    def __init__(self,callback,frames=480):
        import pyaudiowpatch as pyaudio
        self.p=pyaudio.PyAudio()
        try:
            d=self.p.get_default_wasapi_loopback()
            if int(d["defaultSampleRate"])!=48000:
                raise ValueError("Ajuste a saída de som do Windows para 48000 Hz e tente de novo.")
            total=int(d["maxInputChannels"]);self.channels=min(2,total)
            def cb(data,count,time_info,status):
                if total>2:data=np.frombuffer(data,dtype="<i2").reshape(-1,total)[:,:2].tobytes()
                callback(data,count,None,status)
                return (None,pyaudio.paContinue)
            self.s=self.p.open(format=pyaudio.paInt16,channels=total,rate=48000,input=True,
                input_device_index=d["index"],frames_per_buffer=frames,stream_callback=cb,start=False)
            self.latency=self.s.get_input_latency()
        except Exception:
            self.p.terminate();raise
    def start(self):self.s.start_stream()
    def stop(self):self.s.stop_stream()
    def close(self):self.s.close();self.p.terminate()
