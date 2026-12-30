package cpu.physchem.lab;
import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.webkit.*;
import android.widget.Toast;
import android.util.Base64;
import java.io.*;

public class Main extends Activity {
    WebView view;
    byte[] pending;
    protected void onCreate(Bundle b){
        super.onCreate(b);
        view=new WebView(this);
        setContentView(view);
        view.setWebViewClient(new WebViewClient(){
            public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest req){return true;}
        });
        view.getSettings().setAllowFileAccess(false);
        view.getSettings().setAllowContentAccess(false);
        view.getSettings().setBlockNetworkLoads(true);
        view.getSettings().setJavaScriptEnabled(true);
        view.addJavascriptInterface(new Files(),"Mobile");
        view.loadUrl("file:///android_asset/index.html");
    }
    public class Files {
        @JavascriptInterface public void save(String name,String encoded){
            if(encoded.length()>16000000 || !name.matches("[a-zA-Z0-9._-]+"))return;
            runOnUiThread(()->{
                pending=Base64.decode(encoded,Base64.DEFAULT);
                String mime=name.endsWith(".png")?"image/png":name.endsWith(".docx")?"application/vnd.openxmlformats-officedocument.wordprocessingml.document":"text/csv";
                startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(mime).putExtra(Intent.EXTRA_TITLE,name),7);
            });
        }
        @JavascriptInterface public void pick(){
            runOnUiThread(()->startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),8));
        }
    }
    protected void onActivityResult(int code,int status,Intent data){
        super.onActivityResult(code,status,data);
        if(status!=RESULT_OK||data==null||data.getData()==null)return;
        try{
            if(code==7){
                try(OutputStream out=getContentResolver().openOutputStream(data.getData())){out.write(pending);}
                pending=null;
                Toast.makeText(this,"已保存",Toast.LENGTH_SHORT).show();
            }else if(code==8){
                try(InputStream in=getContentResolver().openInputStream(data.getData())){
                    ByteArrayOutputStream buf=new ByteArrayOutputStream();
                    byte[] block=new byte[8192];
                    int n;
                    while((n=in.read(block))!=-1){if(buf.size()+n>1000000)throw new IOException();buf.write(block,0,n);}
                    view.evaluateJavascript("receive('"+Base64.encodeToString(buf.toByteArray(),Base64.NO_WRAP)+"')",null);
                }
            }
        }catch(Exception e){Toast.makeText(this,"文件处理失败，请检查文件和保存位置",Toast.LENGTH_LONG).show();}
    }
    public void onBackPressed(){
        view.evaluateJavascript("backHome()",value->{if("false".equals(value))finish();});
    }
}
