package br.com.smartmonitor.live;

import android.app.Activity;
import android.os.Bundle;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.wifi.WifiManager;
import android.view.View;
import android.view.WindowManager;
import android.widget.*;
import android.text.InputType;

public class MainActivity extends Activity {
    private static final int BG=0xff101823,PANEL=0xff192735,INK=0xffe8eff8,SECOND=0xffa4b3c8,ACCENT=0xff50ddc2;
    private LinearLayout root,connection,monitor;
    private EditText ip,pin,name;
    private TextView status,metrics,volLabel,bufferLabel;
    private Button connect,mute;
    private SeekBar volume,buffer;
    private Receiver receiver; private WifiManager.WifiLock wifiLock;
    private boolean muted; private int generation;
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);
        root=new LinearLayout(this);root.setOrientation(1);root.setPadding(dp(22),dp(28),dp(22),dp(30));root.setBackgroundColor(BG);scroll.addView(root);setContentView(scroll);
        label(root,"SmartMonitor Live",26,INK,true);
        label(root,"Meu retorno • receptor UDP",14,SECOND,false);
        connection=panel(root);status=label(connection,"Desconectado",17,ACCENT,true);
        ip=input(connection,"IP do computador","192.168.1.10",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);
        name=input(connection,"Seu nome","Músico",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);name.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(40)});
        pin=input(connection,"PIN de seis dígitos","",InputType.TYPE_CLASS_NUMBER);pin.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(6)});
        connect=button(connection,"Conectar",true);connect.setOnClickListener(v->{if(receiver==null)start();else stop("Desconectado");});
        monitor=panel(root);label(monitor,"Volume do retorno",18,INK,true);
        volLabel=label(monitor,"15%",16,ACCENT,true);volume=new SeekBar(this);volume.setMax(100);volume.setProgress(15);monitor.addView(volume);
        mute=button(monitor,"Silenciar",false);mute.setOnClickListener(v->{muted=!muted;mute.setText(muted?"Ativar som":"Silenciar");updateVolume();});
        label(monitor,"Buffer de rede",17,INK,true);
        bufferLabel=label(monitor,"40 ms",16,ACCENT,true);buffer=new SeekBar(this);buffer.setMax(38);buffer.setProgress(18);monitor.addView(buffer);
        metrics=label(monitor,"Fila: —   Cortes: —\nBuffer de áudio: —",15,SECOND,false);
        label(root,"Use fone com fio. Comece com volume baixo. A mixagem é atribuída pelo operador no computador.",14,SECOND,false);
        label(root,"Fila e buffer não são a latência total. Mantenha esta tela aberta durante os testes.",13,SECOND,false);
        volume.setOnSeekBarChangeListener(change(()->updateVolume()));
        buffer.setOnSeekBarChangeListener(change(()->{int ms=4+buffer.getProgress()*2;bufferLabel.setText(ms+" ms");if(receiver!=null)receiver.setBuffer(ms);}));
        android.content.SharedPreferences pref=getPreferences(0);ip.setText(pref.getString("ip",""));name.setText(pref.getString("name","Músico"));pin.setText(pref.getString("pin",""));
        if(!ip.getText().toString().isEmpty()&&pin.length()==6)start();
    }
    private void start(){
        String host=ip.getText().toString().trim(),code=pin.getText().toString().trim(),n=name.getText().toString().trim();
        if(host.isEmpty()||!code.matches("[0-9]{6}")){status.setText("Informe o IP e o PIN correto.");return;}
        getPreferences(0).edit().putString("ip",host).putString("name",n).putString("pin",code).apply();
        try{
            WifiManager manager=(WifiManager)getApplicationContext().getSystemService(Context.WIFI_SERVICE);
            if(manager!=null){wifiLock=manager.createWifiLock(android.os.Build.VERSION.SDK_INT>=29?WifiManager.WIFI_MODE_FULL_LOW_LATENCY:WifiManager.WIFI_MODE_FULL_HIGH_PERF,"SmartMonitorLive");wifiLock.setReferenceCounted(false);wifiLock.acquire();}
        }catch(Exception ignored){}
        final int id=++generation;
        receiver=new Receiver(host,code,n.isEmpty()?"Músico":n,(s,q,c,r,a)->runOnUiThread(()->{
            if(id!=generation)return;
            status.setText(s);metrics.setText("Fila: "+q+" ms   Cortes: "+c+"\nBuffer do AudioTrack: "+a+" ms\nPacotes recebidos: "+r);
            if(s.startsWith("Falha"))stop(s);
        }));
        receiver.setBuffer(4+buffer.getProgress()*2);updateVolume();receiver.start();connect.setText("Desconectar");status.setText("Conectando…");
    }
    private void updateVolume(){volLabel.setText(volume.getProgress()+"%");if(receiver!=null)receiver.setVolume(muted?0:volume.getProgress()/100f);}
    private void stop(String s){generation++;if(receiver!=null){receiver.close();receiver=null;}if(wifiLock!=null){try{if(wifiLock.isHeld())wifiLock.release();}catch(Exception ignored){}wifiLock=null;}connect.setText("Conectar");status.setText(s);}
    @Override protected void onStop(){super.onStop();if(receiver!=null)stop("Desconectado • tela fechada");}
    @Override protected void onDestroy(){if(receiver!=null)stop("Desconectado");super.onDestroy();}
    private SeekBar.OnSeekBarChangeListener change(Runnable r){return new SeekBar.OnSeekBarChangeListener(){public void onProgressChanged(SeekBar s,int p,boolean u){r.run();}public void onStartTrackingTouch(SeekBar s){}public void onStopTrackingTouch(SeekBar s){}};}
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private GradientDrawable bg(int color,int radius){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;}
    private LinearLayout panel(LinearLayout p){LinearLayout a=new LinearLayout(this);a.setOrientation(1);a.setPadding(dp(17),dp(17),dp(17),dp(17));a.setBackground(bg(PANEL,16));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.setMargins(0,dp(14),0,dp(6));p.addView(a,lp);return a;}
    private TextView label(LinearLayout p,String s,int size,int color,boolean bold){TextView t=new TextView(this);t.setText(s);t.setTextColor(color);t.setTextSize(size);t.setPadding(0,dp(5),0,dp(5));if(bold)t.setTypeface(null,Typeface.BOLD);p.addView(t);return t;}
    private EditText input(LinearLayout p,String title,String hint,int type){label(p,title,13,SECOND,false);EditText e=new EditText(this);e.setSingleLine();e.setInputType(type);e.setHint(hint);e.setTextColor(INK);e.setHintTextColor(SECOND);e.setPadding(dp(13),dp(10),dp(13),dp(10));e.setBackground(bg(BG,9));p.addView(e,new LinearLayout.LayoutParams(-1,dp(48)));return e;}
    private Button button(LinearLayout p,String title,boolean primary){Button b=new Button(this);b.setText(title);b.setAllCaps(false);b.setTextColor(primary?BG:INK);b.setBackground(bg(primary?ACCENT:0xff304358,10));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,dp(49));lp.setMargins(0,dp(14),0,dp(4));p.addView(b,lp);return b;}
}
