package app.pocketdeck.studio;

import android.app.Activity;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.view.View;
import android.view.WindowManager;
import android.webkit.*;
import org.json.*;
import java.io.*;
import java.net.*;
import java.util.*;
import java.util.concurrent.*;
import java.nio.charset.StandardCharsets;

public class DeckActivity extends Activity {
    private WebView screen;
    private SharedPreferences prefs;
    private final ExecutorService network = Executors.newSingleThreadExecutor();
    private final ExecutorService discovery = Executors.newSingleThreadExecutor();
    private volatile String host, token;
    private void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(5894);
    }
    @Override public void onWindowFocusChanged(boolean focus) {super.onWindowFocusChanged(focus); if(focus) immersive();}
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        immersive();
        prefs=getSharedPreferences("deck",MODE_PRIVATE);
        host=prefs.getString("host",""); token=prefs.getString("token","");
        screen=new WebView(this);
        screen.getSettings().setJavaScriptEnabled(true);
        screen.getSettings().setAllowContentAccess(false);
        screen.getSettings().setBlockNetworkLoads(true);
        screen.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest req){return true;}
        });
        screen.addJavascriptInterface(new Bridge(),"Laptop");
        setContentView(screen); screen.loadUrl("file:///android_asset/deck.html");
    }
    private void event(String type,String value){
        runOnUiThread(()->{if(!isDestroyed())screen.evaluateJavascript("receive("+JSONObject.quote(type)+","+JSONObject.quote(value)+")",null);});
    }
    private JSONObject request(String address,String route,JSONObject body,String credential) throws Exception {
        if(!address.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}") || !InetAddress.getByName(address).isSiteLocalAddress())
            throw new IOException("Enter the laptop’s private Wi-Fi IPv4 address.");
        String origin="http://"+address+":8765";
        HttpURLConnection c=(HttpURLConnection)new URL(origin+route).openConnection(Proxy.NO_PROXY);
        try {
            c.setConnectTimeout(2500);c.setReadTimeout(15000);c.setInstanceFollowRedirects(false);
            c.setRequestMethod("POST");c.setDoOutput(true);c.setRequestProperty("Origin",origin);
            c.setRequestProperty("Content-Type","application/json");
            c.setRequestProperty("Authorization","Bearer "+credential);
            try(OutputStream out=c.getOutputStream()){out.write(body.toString().getBytes(StandardCharsets.UTF_8));}
            int status=c.getResponseCode();
            if(status==401){prefs.edit().remove("token").apply();token="";throw new IOException("Pair again using the laptop code.");}
            if(status==403 || status==429)throw new IOException(status==429?"Try again in one minute.":"Check the six-digit code.");
            InputStream in=status==200?c.getInputStream():c.getErrorStream();
            String line=null;
            if(in!=null)try(BufferedReader reader=new BufferedReader(new InputStreamReader(in,StandardCharsets.UTF_8))){line=reader.readLine();}
            JSONObject data=line==null?new JSONObject():new JSONObject(line);
            if(status!=200)throw new IOException(data.optString("message","Laptop rejected the command."));
            return data;
        } finally {c.disconnect();}
    }
    private String message(Exception e){
        return e instanceof SocketTimeoutException || e instanceof ConnectException || e instanceof NoRouteToHostException
          ?"Laptop unavailable. Check Wi-Fi and the companion.":String.valueOf(e.getMessage());
    }
    public class Bridge {
        @JavascriptInterface public String remembered(){return token.isEmpty()?"":host;}
        @JavascriptInterface public void scan(){ discovery.execute(()->{
            Set<String> seen=new HashSet<>();
            try(DatagramSocket udp=new DatagramSocket()){
                udp.setBroadcast(true);
                byte[] query="PocketDeck discover/1".getBytes(StandardCharsets.UTF_8);
                Set<InetAddress> targets=new HashSet<>();targets.add(InetAddress.getByName("255.255.255.255"));
                for(NetworkInterface nic:Collections.list(NetworkInterface.getNetworkInterfaces()))
                    if(nic.isUp())for(InterfaceAddress a:nic.getInterfaceAddresses())if(a.getBroadcast()!=null)targets.add(a.getBroadcast());
                for(InetAddress a:targets)try{udp.send(new DatagramPacket(query,query.length,a,8765));}catch(IOException ignored){}
                udp.setSoTimeout(300);
                long end=android.os.SystemClock.elapsedRealtime()+2500;
                while(android.os.SystemClock.elapsedRealtime()<end){
                    DatagramPacket p=new DatagramPacket(new byte[512],512);
                    try{udp.receive(p);}catch(SocketTimeoutException timeout){continue;}
                    try {
                        JSONObject peer=new JSONObject(new String(p.getData(),0,p.getLength(),StandardCharsets.UTF_8));
                        String ip=p.getAddress().getHostAddress();
                        if("PocketDeck/1".equals(peer.optString("service")) && seen.add(ip))
                            event("found",peer.put("ip",ip).toString());
                    }catch(JSONException ignored){}
                }
            }catch(Exception e){event("notice","Discovery unavailable. Enter the laptop address below.");}
            event("scanEnd","");
        });}
        @JavascriptInterface public void pair(String address,String code){network.execute(()->{
            try{
                String key=request(address,"/pair",new JSONObject().put("code",code),"").getString("token");
                host=address;token=key;prefs.edit().putString("host",host).putString("token",token).apply();
                event("paired",host);
            }catch(Exception e){event("pairError",message(e));}
        });}
        @JavascriptInterface public void ping(){network.execute(()->{
            try{event("online",request(host,"/ping",new JSONObject(),token).toString());}
            catch(Exception e){event(token.isEmpty()?"unpaired":"offline",message(e));}
        });}
        @JavascriptInterface public void key(String action){network.execute(()->{
            try{request(host,"/key",new JSONObject().put("action",action),token);event("sent","");}
            catch(Exception e){event(token.isEmpty()?"unpaired":"failed",message(e));}
        });}
    }
    @Override protected void onDestroy(){discovery.shutdownNow();network.shutdownNow();screen.removeJavascriptInterface("Laptop");screen.destroy();super.onDestroy();}
}
