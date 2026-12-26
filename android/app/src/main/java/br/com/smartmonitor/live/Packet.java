package br.com.smartmonitor.live;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Arrays;
final class Packet {
    static final int MAX_FRAMES=240;
    final long seq;
    final byte[] pcm;
    Packet(long seq,byte[] pcm){this.seq=seq;this.pcm=pcm;}
    static Packet decode(byte[] data,int n){
        if(n<12||n>data.length)return null;
        ByteBuffer h=ByteBuffer.wrap(data,0,n).order(ByteOrder.BIG_ENDIAN);
        if(h.getInt()!=0x534d4c31)return null;
        long seq=Integer.toUnsignedLong(h.getInt());
        int frames=Short.toUnsignedInt(h.getShort()),ch=Short.toUnsignedInt(h.getShort());
        if(ch!=2||frames<1||frames>MAX_FRAMES||n!=12+frames*4)return null;
        return new Packet(seq,Arrays.copyOfRange(data,12,n));
    }
}
