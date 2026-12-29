import csv,json,sys,webbrowser,threading
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from io import BytesIO,StringIO
from zipfile import ZipFile
from openpyxl import load_workbook
from core import analyze,keys
from report import report,graph
import local_origin

root=Path(__file__).parent
word='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
def parse(data):
    if data.startswith(b'PK'):
        with ZipFile(BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist())>5000000: raise ValueError()
        book=load_workbook(BytesIO(data),read_only=True,data_only=True)
        values=book.active.iter_rows(max_col=20,values_only=True)
    else:
        values=csv.reader(StringIO(data.decode('utf-8-sig')))
    headers=[str(v).strip().lower() for v in next(values)]
    inds=[]
    for aliases in [('temperature_c','temperature (°c)','温度','温度(℃)'),('gauge_kpa','gauge_pressure_kpa','gauge pressure (kpa)','表压'),('air_kpa','atmospheric_pressure_kpa','atmospheric pressure (kpa)','大气压')]:
        inds.append(next(i for i,h in enumerate(headers) if h in aliases))
    rows=[]
    for n,line in enumerate(values,2):
        if n>5000:raise ValueError('文件第 5001 行超出读取范围')
        if all(v in (None,'') for v in line):continue
        if isinstance(line[0],str) and line[0].startswith(('Source:', 'The first formal gauge pressure')) and not any(line[1:]):continue
        try: rows.append(dict(zip(keys,[float(line[i]) for i in inds])))
        except Exception:raise ValueError(f'文件第 {n} 行缺少数值')
    return rows

class VaporPressure:
    def send(self,data,mime='application/json',name=None,status=200):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        if name:self.send_header('Content-Disposition','attachment; filename='+name)
        self.end_headers()
        self.wfile.write(data)
    def log_message(self,*args):
        if sys.stderr:BaseHTTPRequestHandler.log_message(self,*args)
    def experiment_get(self):
        if self.path=='/logo.png':return self.send((root/'logo.png').read_bytes(),'image/png')
        if self.path=='/desktop':return self.send({'exe':bool(getattr(sys,'frozen',False))})
        if self.path=='/api/v1/origin':return self.send({'available':bool(local_origin.runtime())})
        if self.path in ['/','/docs']:
            return self.send((root/('vapor-pressure.html' if self.path=='/' else 'docs.html')).read_bytes(),'text/html;charset=utf-8')
        if self.path=='/api/v1/example':return self.send({'rows':parse((root/'example.csv').read_bytes())})
        if self.path=='/api/v1/template.docx':return self.send(report(),word,'WaterLab.docx')
        if self.path=='/api/v1/template.csv':return self.send((','.join(keys)+'\\r\\n').encode(),'text/csv','WaterLab.csv')
        if self.path=='/api/v1/example.csv':return self.send((root/'example.csv').read_bytes(),'text/csv','example.csv')
        self.send_error(404)
    def experiment_post(self):
        if self.path=='/exit' and getattr(sys,'frozen',False) and self.headers.get('X-WaterLab')=='1' and self.headers.get('Origin')=='http://127.0.0.1:'+str(self.server.server_port):
            if local_origin.lock.locked():return self.send({},status=409)
            self.send({})
            return self.server.shutdown()
        op=self.path.removeprefix('/api/v1/')
        if op not in ['origin','import','analyze','report','pt','fit','csv'] or not self.path.startswith('/api/v1/'):return self.send_error(404)
        if op=='origin':
            host='127.0.0.1:'+str(self.server.server_port)
            if self.headers.get('Host')!=host or self.headers.get('Origin','http://'+host)!='http://'+host or self.headers.get('X-WaterLab')!='1':
                return self.send({'error':'请使用本机版绘图'},status=403)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=2000000:raise ValueError('请求须在 2 MB 以内')
            data=self.rfile.read(size)
            if op=='import':
                try:rows=parse(data)
                except Exception as e:raise ValueError(str(e) if str(e).startswith('文件第') else '请使用模板表头的 UTF-8 CSV 或 XLSX，数据放在活动工作表')
            else:
                if self.headers.get_content_type()!='application/json':raise ValueError('请使用 application/json')
                rows=json.loads(data)['rows']
            result=analyze(rows)
            if op=='origin':return self.send(local_origin.export(result),'application/zip','WaterLab-Origin.zip')
            if op=='report':return self.send(report(result),word,'WaterLab-results.docx')
            if op in ['pt','fit']:return self.send(graph(result,op=='fit'),'image/png')
            if op=='csv':
                f=StringIO()
                w=csv.DictWriter(f,fieldnames=list(result['rows'][0]))
                w.writeheader()
                w.writerows(result['rows'])
                return self.send(f.getvalue().encode('utf-8-sig'),'text/csv','results.csv')
            return self.send(result)
        except (ValueError,TypeError,KeyError,OverflowError) as e:
            self.send({'error':str(e) if isinstance(e,ValueError) else '请提供 rows 数组'},status=400)

