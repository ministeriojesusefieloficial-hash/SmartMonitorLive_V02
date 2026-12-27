package br.com.smartmonitor.live;

import android.app.*;
import android.content.Intent;
import android.os.IBinder;
import android.os.PowerManager;

/** Mantém o retorno tocando com o app em segundo plano ou com a tela apagada. */
public class PlayService extends Service {
    private PowerManager.WakeLock lock;
    @Override public IBinder onBind(Intent i){return null;}
    @Override public int onStartCommand(Intent i,int flags,int id){
        NotificationManager m=(NotificationManager)getSystemService(NOTIFICATION_SERVICE);
        m.createNotificationChannel(new NotificationChannel("retorno","Retorno de palco",NotificationManager.IMPORTANCE_LOW));
        PendingIntent open=PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),PendingIntent.FLAG_IMMUTABLE);
        startForeground(1,new Notification.Builder(this,"retorno").setSmallIcon(R.drawable.icone)
            .setContentTitle("StageReturn WiFi").setContentText("Retorno tocando • toque para abrir").setContentIntent(open).setOngoing(true).build());
        if(lock==null){lock=((PowerManager)getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"StageReturn:audio");lock.acquire(6*60*60*1000L);}
        return START_NOT_STICKY;
    }
    @Override public void onDestroy(){if(lock!=null&&lock.isHeld())lock.release();super.onDestroy();}
}
