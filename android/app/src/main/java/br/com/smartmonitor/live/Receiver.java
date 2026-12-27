package br.com.smartmonitor.live;

import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.os.Process;
import android.os.SystemClock;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.TreeMap;

final class Receiver implements AutoCloseable {
    interface Listener { void status(String text,int queueMs,long cuts,long received,int deviceBufferMs); }
    private final String host,pin,name;
    private final Listener listener;
    private final TreeMap<Long,Packet> queue=new TreeMap<>();
    private volatile boolean running;
    private volatile int bufferMs=40;
    private volatile float volume=.15f;
    private volatile DatagramSocket socket;
    private volatile AudioTrack track;
    private volatile long received,cuts,lastPacket;
    private volatile long rtt=-1;
    private Thread network,playback;
    interface Recorded { void done(byte[] pcm); }
    volatile float peak;
    private volatile java.io.ByteArrayOutputStream rec; private volatile Recorded recorded;
    void record(Recorded r){recorded=r;rec=new java.io.ByteArrayOutputStream();}
    private long expected=-1;
    private int excess,extra;
    private long stableSince;
    private int effective(){return Math.min(200,bufferMs+extra);}
    Receiver(String host,String pin,String name,Listener listener){this.host=host;this.pin=pin;this.name=name.replace("|"," ").replace("\n"," ");this.listener=listener;}
    void setBuffer(int ms){bufferMs=Math.max(4,Math.min(200,ms));}
    void setVolume(float gain){volume=Math.max(0,Math.min(1,gain));AudioTrack t=track;if(t!=null)try{t.setVolume(volume);}catch(Exception ignored){}}
    void start(){running=true;network=new Thread(this::networkLoop,"SML-Network");playback=new Thread(this::playLoop,"SML-Playback");network.start();playback.start();}
    private int queuedMs(){synchronized(queue){int bytes=0;for(Packet p:queue.values())bytes+=p.pcm.length;return bytes/192;}}
    private void networkLoop(){
        try(DatagramSocket s=new DatagramSocket()){
            socket=s;s.connect(InetAddress.getByName(host),8766);s.setSoTimeout(150);
            long hello=0;byte[] buf=new byte[1024];
            while(running){
                long now=SystemClock.elapsedRealtime();
                if(now-hello>=900||hello==0){
                    byte[] m=("HELLO|"+pin+"|"+name+"|"+cuts+"|"+rtt+"|"+queuedMs()).getBytes(StandardCharsets.UTF_8);
                    s.send(new DatagramPacket(m,m.length));hello=now;
                }
                try{
                    DatagramPacket d=new DatagramPacket(buf,buf.length);s.receive(d);
                    if(d.getLength()==2&&d.getData()[0]=='O'&&d.getData()[1]=='K'){rtt=SystemClock.elapsedRealtime()-hello;continue;}
                    Packet p=Packet.decode(d.getData(),d.getLength());if(p==null)continue;
                    lastPacket=SystemClock.elapsedRealtime();
                    synchronized(queue){
                        if(expected>=0&&p.seq<expected)continue;
                        if(queue.putIfAbsent(p.seq,p)==null)received++;
                        int max=effective()/5+24;
                        while(queue.size()>max){queue.pollFirstEntry();cuts++;}
                        queue.notifyAll();
                    }
                }catch(SocketTimeoutException ignored){}
            }
        }catch(Exception e){if(running){running=false;listener.status("Falha de rede: "+e.getMessage(),0,cuts,received,0);}}
    }
    private void playLoop(){
        AudioTrack t=null;
        try{
            Process.setThreadPriority(Process.THREAD_PRIORITY_AUDIO);
            int min=AudioTrack.getMinBufferSize(48000,AudioFormat.CHANNEL_OUT_STEREO,AudioFormat.ENCODING_PCM_16BIT);
            if(min<=0)throw new IllegalStateException("Saída 48 kHz indisponível");
            t=new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
                .setAudioFormat(new AudioFormat.Builder().setSampleRate(48000).setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).setEncoding(AudioFormat.ENCODING_PCM_16BIT).build())
                .setBufferSizeInBytes(Math.max(min*2,48*200*4)).setTransferMode(AudioTrack.MODE_STREAM)
                .setPerformanceMode(AudioTrack.PERFORMANCE_MODE_LOW_LATENCY).build();
            if(t.getState()!=AudioTrack.STATE_INITIALIZED)throw new IllegalStateException("AudioTrack não inicializado");
            track=t;t.setVolume(volume);
            int desired=Math.min(t.getBufferCapacityInFrames(),1920); int underruns=0; // começa com 40 ms de saída
            t.setBufferSizeInFrames(desired);
            byte[] silence=new byte[240*4]; long report=0; boolean primed=false;
            t.play();
            while(running){
                byte[] out=silence;
                synchronized(queue){
                    long t0=SystemClock.elapsedRealtime();
                    if(t0-stableSince>10000){extra=Math.max(0,extra-10);stableSince=t0;}
                    int target=Math.max(2,effective()/5);
                    // Reseta após perda prolongada; não toca áudio antigo acumulado.
                    if(lastPacket==0||SystemClock.elapsedRealtime()-lastPacket>350){
                        queue.clear();expected=-1;primed=false;
                    }
                    if(!primed&&queue.size()>=target){expected=queue.firstKey();primed=true;}
                    if(primed){
                        // Excesso pequeno: descarta 1 pacote (5 ms) a cada 100 ms; só corta em bloco se acumular muito.
                        if(queue.size()>target+8){
                            while(queue.size()>target){queue.pollFirstEntry();cuts++;}
                            expected=queue.firstKey();
                        }else if(queue.size()>target+4){
                            if(++excess>=20){excess=0;queue.pollFirstEntry();cuts++;if(!queue.isEmpty())expected=queue.firstKey();}
                        }else excess=0;
                        Packet p=queue.remove(expected);
                        if(p!=null){out=p.pcm;expected=(expected+1)&0xffffffffL;}
                        else{
                            if(!queue.isEmpty()&&queue.firstKey()>expected){
                                cuts++;expected++;if(queue.firstKey()-expected>5){primed=false;expected=-1;}
                            }else{cuts++;primed=false;expected=-1;extra=Math.min(160,extra+20);stableSince=t0;}
                        }
                    }
                }
                int top=0;for(int i=1;i<out.length;i+=8){int v=Math.abs((short)((out[i]<<8)|(out[i-1]&255)));if(v>top)top=v;}peak=top/32768f;
                java.io.ByteArrayOutputStream take=rec;
                if(take!=null){take.write(out,0,out.length);if(take.size()>=48000*4*20){rec=null;recorded.done(take.toByteArray());}}
                int off=0;
                while(off<out.length&&running){
                    int n=t.write(out,off,out.length-off,AudioTrack.WRITE_BLOCKING);
                    if(n<0)throw new IllegalStateException("Saída de áudio: "+n);
                    if(n==0){SystemClock.sleep(1);continue;}off+=n;
                }
                long now=SystemClock.elapsedRealtime();
                if(now-report>400){report=now;
                    // Saída do aparelho ficou sem áudio: não aparece em "Cortes". Aumenta a reserva em 10 ms.
                    int u=t.getUnderrunCount();
                    if(u>underruns){underruns=u;t.setBufferSizeInFrames(Math.min(Math.min(3840,t.getBufferCapacityInFrames()),t.getBufferSizeInFrames()+480));}
                    String out2="\nFalhas de saída: "+u+" • saída "+t.getBufferSizeInFrames()*1000/48000+" ms";listener.status(lastPacket!=0&&now-lastPacket<350?"Recebendo • "+(rtt<0?"RTT pendente":((rtt<=6?"rede ótima":rtt<=18?"rede boa":rtt<=35?"rede instável":"rede ruim")+" • "+rtt+" ms RTT"))+out2:"Aguardando áudio / confira PIN"+out2,queuedMs(),cuts,received,effective());}
            }
        }catch(Exception e){if(running){running=false;listener.status("Falha de áudio: "+e.getMessage(),0,cuts,received,0);}}
        finally{track=null;if(t!=null){try{t.pause();t.flush();t.stop();}catch(Exception ignored){}t.release();}DatagramSocket s=socket;if(s!=null)s.close();}
    }
    public void close(){running=false;DatagramSocket s=socket;if(s!=null)s.close();synchronized(queue){queue.clear();queue.notifyAll();}}
}
