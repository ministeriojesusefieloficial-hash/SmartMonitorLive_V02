package br.com.smartmonitor.live;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.*;
import android.net.wifi.WifiManager;
import android.os.Bundle;
import android.text.InputType;
import android.view.*;
import android.widget.*;

public class MainActivity extends Activity {
    private static final int BG=0xff080c12,INK=0xffe8eff8,SECOND=0xffa4b3c8,ACCENT=0xff00c8f0;
    private Receiver receiver; private WifiManager.WifiLock wifiLock;
    private SharedPreferences pref; private TextView status; private Button connect;
    private float level=.15f; private boolean muted; private int generation;

    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        if(android.os.Build.VERSION.SDK_INT>=33)requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"},1);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        pref=getPreferences(0); level=pref.getFloat("level",.15f);
        if(pref.getString("pin","").length()==6)player(); else login("");
    }
    private LinearLayout screen(){
        LinearLayout r=new LinearLayout(this);r.setOrientation(1);r.setPadding(dp(22),dp(36),dp(22),dp(22));r.setBackgroundColor(BG);setContentView(r);return r;
    }
    private TextView text(LinearLayout p,String s,int size,int color){
        TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);t.setGravity(Gravity.CENTER);t.setPadding(0,dp(6),0,dp(6));p.addView(t,new LinearLayout.LayoutParams(-1,-2));return t;
    }
    private EditText field(LinearLayout p,String hint,String value,int type){
        EditText e=new EditText(this);e.setSingleLine();e.setInputType(type);e.setHint(hint);e.setText(value);e.setTextColor(INK);e.setHintTextColor(SECOND);p.addView(e,new LinearLayout.LayoutParams(-1,dp(54)));return e;
    }
    private Button button(LinearLayout p,String s){Button x=new Button(this);x.setText(s);x.setAllCaps(false);p.addView(x,new LinearLayout.LayoutParams(-1,dp(54)));return x;}

    private void login(String message){
        LinearLayout r=screen();
        ImageView logo=new ImageView(this);logo.setImageResource(R.drawable.logo);logo.setAdjustViewBounds(true);r.addView(logo,new LinearLayout.LayoutParams(-1,-2));text(r,"Entre com o seu canal",15,SECOND);
        EditText ip=field(r,"IP do computador",pref.getString("ip",""),InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        EditText pin=field(r,"PIN do canal (6 números)",pref.getString("pin",""),InputType.TYPE_CLASS_NUMBER);
        Button enter=button(r,"Conectar");text(r,message,15,ACCENT);
        TextView info=text(r,"O PIN aparece no computador, ao tocar no status do canal.",14,SECOND);
        enter.setOnClickListener(v->{
            String host=ip.getText().toString().trim().replaceFirst("^https?://","").replaceFirst("[:/].*$",""),code=pin.getText().toString().trim();
            if(host.isEmpty()||!code.matches("[0-9]{6}")){info.setText("Informe o IP e o PIN de 6 números.");return;}
            pref.edit().putString("ip",host).putString("pin",code).remove("name").remove("user").apply();
            player();
        });
    }
    private android.graphics.drawable.GradientDrawable box(int color,int stroke){
        android.graphics.drawable.GradientDrawable g=new android.graphics.drawable.GradientDrawable();
        g.setColor(color);g.setCornerRadius(dp(14));g.setStroke(dp(1),stroke);return g;
    }
    private Button styled(LinearLayout p,String label,float weight){
        Button b=new Button(this);b.setText(label);b.setAllCaps(false);b.setTextColor(INK);b.setTextSize(16);b.setBackground(box(0xff151c24,0xff1f6f9a));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(weight>0?0:-1,dp(56),weight);lp.setMargins(dp(4),dp(5),dp(4),dp(5));p.addView(b,lp);return b;
    }
    private void player(){
        LinearLayout r=screen();r.setPadding(dp(14),dp(30),dp(14),dp(14));
        ImageView logo=new ImageView(this);logo.setImageResource(R.drawable.logo);logo.setAdjustViewBounds(true);r.addView(logo,new LinearLayout.LayoutParams(-1,dp(72)));
        LinearLayout card=new LinearLayout(this);card.setOrientation(1);card.setPadding(dp(12),dp(6),dp(12),dp(6));card.setBackground(box(0xff10151d,0xff25415a));r.addView(card,new LinearLayout.LayoutParams(-1,-2));
        text(card,pref.getString("name","Meu retorno"),22,INK);status=text(card,"Desconectado",13,ACCENT);
        r.addView(new Fader(this),new LinearLayout.LayoutParams(-1,0,1));
        Button mute=styled(r,muted?"Reativar áudio":"Silenciar",0);if(muted)mute.setBackground(box(0xff7f1d1d,0xffef4444));
        mute.setOnClickListener(v->{muted=!muted;mute.setText(muted?"Reativar áudio":"Silenciar");mute.setBackground(muted?box(0xff7f1d1d,0xffef4444):box(0xff151c24,0xff1f6f9a));apply();});
        LinearLayout row=new LinearLayout(this);r.addView(row,new LinearLayout.LayoutParams(-1,-2));
        connect=styled(row,"Conectar",1);connect.setOnClickListener(v->{if(receiver==null)start();else stop("Desconectado");});
        styled(row,"Ajustes",1).setOnClickListener(v->menu());
        start();
    }
    private void menu(){
        new android.app.AlertDialog.Builder(this).setTitle("Ajustes").setItems(new String[]{"Buffer de rede","Gravar 20 s","Trocar PIN","O que significam os números"},(d,i)->{
            if(i==0)settings();
            else if(i==3)new android.app.AlertDialog.Builder(this).setTitle("Legenda").setMessage(
                "Buffer: reserva de áudio contra falhas do Wi-Fi. Menor = menos atraso, mais risco de corte. O app pode somar até 40 ms sozinho; o valor na tela já inclui isso.\n\n"+
                "Fila: áudio esperando para tocar agora. É atraso.\n\n"+
                "Saída: reserva do celular antes do alto-falante ou fone. Também é atraso.\n\n"+
                "RTT: ida e volta pela rede. Não é o atraso do som.\n\n"+
                "Cortes: pacotes perdidos ou descartados. Falhas de saída: o celular ficou sem áudio para tocar.\n\n"+
                "Para menos atraso, escolha 20 ms. Se picotar, suba para 40 ms.").setPositiveButton("Entendi",null).show();
            else if(i==2){stop("");pref.edit().remove("pin").apply();login("");}
            else if(receiver==null)status.setText("Conecte antes de gravar.");
            else{Toast.makeText(this,"Gravando 20 s…",Toast.LENGTH_LONG).show();
                receiver.record(pcm->{String result=save(pcm);runOnUiThread(()->Toast.makeText(this,result,Toast.LENGTH_LONG).show());});}
        }).show();
    }
    private void apply(){if(receiver!=null)receiver.setVolume(muted?0:level);}
    private void start(){
        try{
            WifiManager w=(WifiManager)getApplicationContext().getSystemService(Context.WIFI_SERVICE);
            wifiLock=w.createWifiLock(android.os.Build.VERSION.SDK_INT>=29?WifiManager.WIFI_MODE_FULL_LOW_LATENCY:WifiManager.WIFI_MODE_FULL_HIGH_PERF,"SmartMonitorLive");wifiLock.acquire();
        }catch(Exception ignored){}
        final int id=++generation;
        receiver=new Receiver(pref.getString("ip",""),pref.getString("pin",""),"Celular",(s,q,c,n,a)->runOnUiThread(()->{
            if(id!=generation)return;
            status.setText(s.startsWith("Aguardando")?"Aguardando áudio. Se persistir, toque em Trocar PIN e confira o número.":s+"\nCortes: "+c+" • buffer "+a+" ms • fila "+Math.round(q)+" ms");
            if(s.startsWith("Falha"))stop(s);
        }));
        startForegroundService(new android.content.Intent(this,PlayService.class));
        receiver.setBuffer(pref.getInt("buffer",40));apply();receiver.start();connect.setText("Desconectar");status.setText("Conectando…");
    }
    private void stop(String s){
        stopService(new android.content.Intent(this,PlayService.class));
        generation++;if(receiver!=null){receiver.close();receiver=null;}
        if(wifiLock!=null){try{if(wifiLock.isHeld())wifiLock.release();}catch(Exception ignored){}wifiLock=null;}
        if(connect!=null)connect.setText("Conectar");if(status!=null)status.setText(s);
    }
    private String save(byte[] pcm){
        String file="StageReturn_APK_"+System.currentTimeMillis()/1000+".wav";
        java.nio.ByteBuffer h=java.nio.ByteBuffer.allocate(44).order(java.nio.ByteOrder.LITTLE_ENDIAN);
        h.put("RIFF".getBytes()).putInt(36+pcm.length).put("WAVEfmt ".getBytes()).putInt(16).putShort((short)1).putShort((short)2)
         .putInt(48000).putInt(192000).putShort((short)4).putShort((short)16).put("data".getBytes()).putInt(pcm.length);
        try{
            java.io.OutputStream o; String where="Downloads";
            if(android.os.Build.VERSION.SDK_INT>=29){
                android.content.ContentValues v=new android.content.ContentValues();
                v.put("_display_name",file);v.put("mime_type","audio/wav");
                o=getContentResolver().openOutputStream(getContentResolver().insert(android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI,v));
            }else{java.io.File f=new java.io.File(getExternalFilesDir(null),file);where=f.getAbsolutePath();o=new java.io.FileOutputStream(f);}
            try(java.io.OutputStream out=o){out.write(h.array());out.write(pcm);}
            return "Salvo em "+where+": "+file;
        }catch(Exception e){return "Não foi possível salvar: "+e.getMessage();}
    }
    private void settings(){
        final int[] values={20,40,80,150};
        String[] names={"Menor atraso (20 ms)","Equilibrado (40 ms)","Estável (80 ms)","Wi-Fi difícil (150 ms)"};
        int current=1;for(int i=0;i<values.length;i++)if(values[i]==pref.getInt("buffer",40))current=i;
        new android.app.AlertDialog.Builder(this).setTitle("Buffer de rede")
            .setSingleChoiceItems(names,current,(d,i)->{pref.edit().putInt("buffer",values[i]).apply();if(receiver!=null)receiver.setBuffer(values[i]);d.dismiss();})
            .setNegativeButton("Fechar",null).show();
    }
    // O som continua ao trocar de app; só para em Desconectar ou quando o app é fechado.
    @Override protected void onDestroy(){stop("");super.onDestroy();}
    @Override public void onBackPressed(){if(receiver!=null)moveTaskToBack(true);else super.onBackPressed();}
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}

    /** Fader de mesa: só responde quando o toque começa sobre o botão. */
    private final class Fader extends View {
        private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        private boolean dragging; private float grab,meter;
        Fader(Context c){super(c);}
        private float top(){return dp(44);}
        private float bottom(){return getHeight()-dp(44);}
        private float y(float v){return bottom()-(bottom()-top())*v;}
        private void box(Canvas c,float l,float t,float r,float b,int color){p.setColor(color);c.drawRoundRect(l,t,r,b,dp(6),dp(6),p);}
        @Override protected void onDraw(Canvas c){
            float x=getWidth()/2f,y=y(level);
            // Escala em dB
            p.setTextSize(dp(12));p.setTextAlign(Paint.Align.RIGHT);
            float[] marks={1f,.63f,.40f,.22f,.06f,0f};String[] names={"0","-4","-8","-13","-24","-∞"};
            for(int i=0;i<marks.length;i++){p.setColor(SECOND);c.drawText(names[i],x-dp(56),y(marks[i])+dp(4),p);p.setColor(0xff334155);c.drawRect(x-dp(50),y(marks[i]),x-dp(16),y(marks[i])+dp(1),p);}
            box(c,x-dp(7),top(),x+dp(7),bottom(),0xff05080d);box(c,x-dp(4),y,x+dp(4),bottom(),ACCENT);
            // Botão metálico
            p.setShader(new LinearGradient(0,y-dp(38),0,y+dp(38),new int[]{0xfff5f7fa,0xff8b97a8,0xffdfe5ec,0xff6b7686},null,Shader.TileMode.CLAMP));
            c.drawRoundRect(x-dp(34),y-dp(38),x+dp(34),y+dp(38),dp(9),dp(9),p);p.setShader(null);
            p.setColor(0x66000000);for(int k=1;k<4;k++){c.drawRect(x-dp(28),y-dp(8+k*7),x+dp(28),y-dp(7+k*7),p);c.drawRect(x-dp(28),y+dp(7+k*7),x+dp(28),y+dp(8+k*7),p);}
            box(c,x-dp(32),y-dp(3),x+dp(32),y+dp(3),ACCENT);
            // Medidor de LEDs com o sinal recebido
            float now=receiver==null?0:receiver.peak;meter=Math.max(now,meter*.85f);
            float db=meter>0?(float)(20*Math.log10(meter)):-60;int lit=Math.round((db+48)/48*20);
            float left=dp(14),step=(bottom()-top())/20;
            for(int i=0;i<20;i++){int color=i>=18?0xffef4444:i>=14?0xfffacc15:0xff22c55e;
                box(c,left,bottom()-(i+1)*step+dp(2),left+dp(20),bottom()-i*step,i<lit?color:0xff17202b);}
            p.setTextAlign(Paint.Align.CENTER);p.setColor(SECOND);p.setTextSize(dp(11));c.drawText("SINAL",left+dp(10),bottom()+dp(18),p);
            float bx=getWidth()-dp(48),mid=(top()+bottom())/2;
            box(c,bx-dp(42),mid-dp(36),bx+dp(42),mid+dp(36),0xff151c24);
            p.setColor(INK);p.setTextSize(dp(12));c.drawText("Volume",bx,mid-dp(14),p);
            p.setColor(ACCENT);p.setTextSize(dp(28));c.drawText(Math.round(level*100)+"%",bx,mid+dp(22),p);
            postInvalidateDelayed(80);
        }
        @Override public boolean onTouchEvent(MotionEvent e){
            float x=getWidth()/2f,y=y(level);
            switch(e.getActionMasked()){
                case MotionEvent.ACTION_DOWN:
                    dragging=Math.abs(e.getX()-x)<=dp(42)&&Math.abs(e.getY()-y)<=dp(46);
                    grab=e.getY()-y;return dragging;
                case MotionEvent.ACTION_MOVE:
                    if(dragging){level=Math.max(0,Math.min(1,(bottom()-(e.getY()-grab))/(bottom()-top())));apply();invalidate();}
                    return true;
                default:
                    dragging=false;pref.edit().putFloat("level",level).apply();return true;
            }
        }
    }
}
