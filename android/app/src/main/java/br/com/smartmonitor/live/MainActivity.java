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
    private boolean resume; private float level=.15f; private boolean muted; private int generation;

    @Override public void onCreate(Bundle b){
        super.onCreate(b);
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
    private void player(){
        LinearLayout r=screen();
        text(r,pref.getString("name","Meu retorno"),26,INK);status=text(r,"Desconectado",15,ACCENT);
        r.addView(new Fader(this),new LinearLayout.LayoutParams(-1,0,1));
        Button mute=button(r,muted?"Ativar som":"Silenciar");mute.setOnClickListener(v->{muted=!muted;mute.setText(muted?"Ativar som":"Silenciar");apply();});
        connect=button(r,"Conectar");connect.setOnClickListener(v->{if(receiver==null)start();else stop("Desconectado");});
        Button record=button(r,"Gravar 20 s");record.setOnClickListener(v->{
            if(receiver==null){status.setText("Conecte antes de gravar.");return;}
            record.setEnabled(false);record.setText("Gravando…");
            receiver.record(pcm->{String result=save(pcm);runOnUiThread(()->{record.setEnabled(true);record.setText("Gravar 20 s");new android.app.AlertDialog.Builder(this).setMessage(result).setPositiveButton("OK",null).show();});});
        });
        button(r,"Ajustes de conexão").setOnClickListener(v->settings());
        button(r,"Trocar PIN").setOnClickListener(v->{stop("");pref.edit().remove("pin").apply();login("");});
        start();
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
            status.setText(s.startsWith("Aguardando")?"Aguardando áudio. Se persistir, toque em Trocar PIN e confira o número.":s+"\nCortes: "+c+" • buffer "+a+" ms");
            if(s.startsWith("Falha"))stop(s);
        }));
        receiver.setBuffer(pref.getInt("buffer",40));apply();receiver.start();connect.setText("Desconectar");status.setText("Conectando…");
    }
    private void stop(String s){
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
    // Volta a ouvir sozinho quando o app é reaberto.
    @Override protected void onStop(){super.onStop();if(receiver!=null){resume=true;stop("Desconectado • tela fechada");}}
    @Override protected void onRestart(){super.onRestart();if(resume&&receiver==null){resume=false;start();}}
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}

    /** Fader vertical longo: arraste para ajustar o volume. */
    private final class Fader extends View {
        private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        Fader(Context c){super(c);}
        @Override protected void onDraw(Canvas c){
            float x=getWidth()/2f,top=dp(50),bottom=getHeight()-dp(50),y=bottom-(bottom-top)*level;
            p.setColor(0xff05090e);c.drawRoundRect(x-dp(5),top,x+dp(5),bottom,dp(5),dp(5),p);
            p.setColor(ACCENT);c.drawRect(x-dp(3),y,x+dp(3),bottom,p);
            p.setColor(0xffcfd8e3);c.drawRoundRect(x-dp(40),y-dp(30),x+dp(40),y+dp(30),dp(9),dp(9),p);
            p.setColor(ACCENT);c.drawRect(x-dp(36),y-dp(3),x+dp(36),y+dp(3),p);
            p.setColor(INK);p.setTextAlign(Paint.Align.CENTER);p.setTextSize(dp(18));c.drawText(Math.round(level*100)+"%",x,getHeight()-dp(4),p);
        }
        @Override public boolean onTouchEvent(MotionEvent e){
            float top=dp(50),bottom=getHeight()-dp(50);
            level=Math.max(0,Math.min(1,(bottom-e.getY())/(bottom-top)));apply();invalidate();
            if(e.getAction()==MotionEvent.ACTION_UP)pref.edit().putFloat("level",level).apply();
            return true;
        }
    }
}
