"""Single-process WSGI email gate. Run production behind an HTTPS proxy."""
import hashlib,hmac,json,os,re,secrets,smtplib,sqlite3,ssl,threading,time
from email.message import EmailMessage
from http.cookies import SimpleCookie,CookieError
from pathlib import Path

HERE=Path(__file__).resolve().parent

def smtp_sender():
    host,user,password,sender=[os.environ['LAB_SMTP_'+s] for s in ('HOST','USER','PASSWORD','FROM')]
    port=int(os.environ.get('LAB_SMTP_PORT','465'))
    if not all([host,user,password,sender]):raise ValueError('Missing SMTP settings')
    def send(address,code):
        msg=EmailMessage()
        msg['From']=sender
        msg['To']=address
        msg['Subject']='PhysChem CPU Lab 邮箱验证码'
        msg.set_content(f'你的验证码是 {code}，5 分钟内有效。请勿转发。如非本人操作，请忽略。')
        with smtplib.SMTP_SSL(host,port,timeout=10,context=ssl.create_default_context()) as client:
            client.login(user,password)
            client.send_message(msg)
    return send

class Portal:
    def __init__(self,origin,secret,db,send,html,demo=False):
        if not demo and (not re.fullmatch(r'https://[a-zA-Z0-9.-]+(:\d+)?',origin) or len(secret)<32):
            raise ValueError('Set HTTPS origin and a random 32-byte secret')
        if demo and origin!='http://127.0.0.1:8899':raise ValueError('Demo is local only')
        self.origin,self.secret,self.send,self.demo=origin,secret,send,demo
        self.cookie='lab_demo' if demo else '__Host-lab'
        self.lock=threading.Lock()
        self.db=sqlite3.connect(db,check_same_thread=False)
        self.db.execute('CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY)')
        self.codes,self.sessions,self.limits={},{},{}
        self.login=(HERE/'login.html').read_text('utf8').replace('DEMO_NOTICE',
            '本机模拟邮箱 · 仅使用 student@example.test，验证码将在此显示。' if demo else '').encode()
        self.html=html.replace('<body>', '<body>').replace('<header>',"""<div style="text-align:center;background:#e1f2ed;padding:5px">本页计算在浏览器完成　<button onclick="account('logout')">退出登录</button> <button onclick="account('delete')">注销账号</button></div>
<script>
async function account(action){
 if(!confirm(action==='delete'?'删除账号并退出所有会话？请先导出数据。':'退出前请先保存实验数据。确认退出？'))return
 const r=await fetch('/auth/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})
 if(r.ok||r.status===401)location.replace('/');else alert('操作未完成，请重试。')
}
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
</script><header>""",1).encode()

    def digest(self,*parts):
        return hmac.new(self.secret,'\0'.join(parts).encode(),hashlib.sha256).hexdigest()

    def allow(self,key,count,period,now):
        used,end=self.limits.get(key,(0,now+period))
        if used>=count:return False
        self.limits[key]=(used+1,end)
        return True

    def __call__(self,e,start):
        def reply(status,msg,token=None):
            headers=[('Cache-Control','private, no-store'),('Referrer-Policy','no-referrer'),
                ('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),
                ('Content-Security-Policy',"default-src 'none'; frame-src 'self'; img-src data:; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")]
            if token is not None:
                headers.append(('Set-Cookie',f'{self.cookie}={token}; Path=/; Max-Age={28800 if token else 0}; HttpOnly; SameSite=Strict'+('' if self.demo else '; Secure')))
            if isinstance(msg,bytes):mime='text/html'
            else:mime='application/json';msg=json.dumps(msg).encode()
            headers.append(('Content-Type',mime+'; charset=utf-8'))
            headers.append(('Content-Length',str(len(msg))))
            start(str(status)+' '+{200:'OK',400:'Bad Request',401:'Unauthorized',403:'Forbidden',404:'Not Found',429:'Too Many Requests',503:'Unavailable'}[status],headers)
            return [msg]
        path=e['PATH_INFO']
        if e.get('HTTP_HOST')!=self.origin.split('//')[1]:return reply(403,'地址不匹配')
        cookies=SimpleCookie()
        try:cookies.load(e.get('HTTP_COOKIE',''))
        except CookieError:return reply(400,'请清除站点 Cookie')
        sid=self.digest('sid',cookies[self.cookie].value if self.cookie in cookies else '')
        now=time.time()
        with self.lock:
            for store in [self.sessions,self.codes,self.limits]:
                for key in [k for k,v in store.items() if v[-1]<=now]:del store[key]
            if path=='/' and e['REQUEST_METHOD']=='GET':
                return reply(200,self.html if sid in self.sessions else self.login)
            if path not in ['/auth/send','/auth/verify','/auth/logout','/auth/delete']:return reply(404,'未找到')
            if e['REQUEST_METHOD']!='POST' or e.get('HTTP_ORIGIN')!=self.origin or e.get('CONTENT_TYPE','').split(';')[0]!='application/json':return reply(403,'请求来源无效')
            try:
                n=int(e.get('CONTENT_LENGTH') or 0)
                if not 0<n<=2048:raise ValueError()
                payload=json.loads(e['wsgi.input'].read(n))
                if not isinstance(payload,dict):raise ValueError()
            except (ValueError,RecursionError):return reply(400,'请求无效')
            if path in ['/auth/logout','/auth/delete']:
                if sid not in self.sessions:return reply(401,'请重新登录')
                uid=self.sessions.pop(sid)[0]
                if path.endswith('delete'):
                    with self.db:self.db.execute('DELETE FROM accounts WHERE id=?',(uid,))
                    self.codes.pop(uid,None)
                    self.sessions={k:v for k,v in self.sessions.items() if v[0]!=uid}
                return reply(200,{},'')
            address=str(payload.get('email','')).strip().lower()
            if self.demo and address!='student@example.test':return reply(400,'演示仅接受 student@example.test')
            if len(address)>254 or not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_\x60{|}~-]{1,64}@[a-z0-9-]+(?:\.[a-z0-9-]+)+",address):
                return reply(400,'请检查邮箱格式')
            uid=self.digest('account',address)
            if path.endswith('verify'):
                rec=self.codes.get(uid)
                code=str(payload.get('code',''))
                if not rec or not hmac.compare_digest(rec[0],self.digest('otp',uid,code)):
                    if rec:
                        rec[1]-=1
                        if not rec[1]:self.codes.pop(uid)
                    return reply(400,'验证码错误或已过期，请检查或重新获取。')
                self.codes.pop(uid)
                with self.db:self.db.execute('INSERT OR IGNORE INTO accounts VALUES (?)',(uid,))
                token=secrets.token_urlsafe(32)
                self.sessions.pop(sid,None)
                self.sessions[self.digest('sid',token)]=(uid,now+28800)
                return reply(200,{},token)
            if not (self.allow('requests',300,60,now) and self.allow('minute'+uid,1,60,now) and self.allow('hour'+uid,5,3600,now) and self.allow('global',100,3600,now)):
                return reply(429,'请求较频繁，请稍后再试。')
            code=f'{secrets.randbelow(1000000):06d}'
            rec=[self.digest('otp',uid,code),5,now+300]
            self.codes[uid]=rec
        try:self.send(address,code)
        except Exception:
            with self.lock:
                if self.codes.get(uid) is rec:self.codes.pop(uid)
            return reply(503,'暂时无法发送，请稍后重试。')
        return reply(200,{'demo':code} if self.demo else {})

def create():
    return Portal(os.environ['LAB_ORIGIN'],bytes.fromhex(os.environ['LAB_SECRET']),
        os.environ['LAB_DB'],smtp_sender(),(HERE/'site.html').read_text('utf8'))

if __name__=='__main__':
    from wsgiref.simple_server import make_server,WSGIRequestHandler
    class Quiet(WSGIRequestHandler):
        def log_message(self,*args):pass
    app=Portal('http://127.0.0.1:8899',secrets.token_bytes(32),':memory:',lambda a,c:None,
               (HERE/'site.html').read_text('utf8'),True)
    make_server('127.0.0.1',8899,app,handler_class=Quiet).serve_forever()
