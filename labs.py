import csv,json,math
from io import BytesIO,StringIO
from pathlib import Path
from docx import Document
from docx.shared import Cm
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from readings import heat_rows

catalog=[
 dict(id='acetic-acid',code='05',category='电化学',title='醋酸电离平衡常数测定',description='从六组电导率读数出发，用奥斯特瓦尔德稀释定律求电离常数。'),
 dict(id='heat-of-solution',code='C3',category='热化学',title='硝酸钾溶解热测定',description='分析温度随时间的变化，用雷诺校正和电加热标定求摩尔溶解焓。')]
acid=dict(title='Ionization constant of acetic acid',keys=['c_mol_L','conductivity_S_m'],params={},
 rows=[[.105,.0633],[.0525,.0448],[.0262,.0308],[.0131,.0219],[.00656,.01551],[.00328,.0108]])
heat=dict(title='Heat of solution of KNO3',keys=['time_s','temperature_C'],rows=heat_rows,
 params=dict(power_W=2,start_s=1667,end_s=2149,mass_g=3.3475,M=101.1,AB1=8,AB2=12,CD1=23,CD2=27,EF1=37,EF2=40,salt_min=12.77,elec_min=32.12))
for i,row in enumerate(acid["rows"]):row[0]=.105/2**i
def fit(x,y):
    if len(x)<2 or np.ptp(x)==0:raise ValueError('每段拟合需要至少两个不同的横坐标')
    m,b=map(float,np.polyfit(x,y,1))
    r=None if np.ptp(y)==0 else float(np.corrcoef(x,y)[0,1])
    return m,b,r

def analyze(spec,d):
    x,y=np.asarray(d['rows'],dtype=float).T
    if not 3<=len(x)<=10000 or not np.isfinite([x,y]).all() or np.max(np.abs([x,y]))>1e8:raise ValueError('请输入 3–10000 行有效数据')
    p={k:float(d['params'][k]) for k in spec['params']}
    if not all(math.isfinite(v) and 0<v<1e8 for v in p.values()):raise ValueError('参数应为有限正数')
    lines=[]
    if spec is acid:
        if min(x)<=0 or min(y)<=0:raise ValueError('浓度和电导率必须为正')
        L=y/(1000*x)
        X,Y=x*L,1/L
        k,b,r=fit(X,Y)
        if k<=0 or b<=0:raise ValueError('斜率或截距非正，无法求物理有效的电离常数，请检查读数')
        metrics={'Ka (mol/L)':b*b/k,'Lambda_inf (S m2/mol)':1/b,'Slope':k,'Intercept':b,'Pearson r':r}
        rows=[dict(c_mol_L=c,conductivity_S_m=g,Lambda=l,cLambda=i,inverseLambda=j) for c,g,l,i,j in zip(x,y,L,X,Y)]
        lines=[['Fit',min(X),max(X),k,b]]
        labels=['c Lambda (S m2/L)','1/Lambda (mol/S/m2)']
    else:
        X,Y=x/60,y
        if np.any(np.diff(X)<=0):raise ValueError('时间必须严格递增，单位为秒')
        s,e=p['salt_min'],p['elec_min']
        if not X[0]<=p['AB1']<p['AB2']<=s<=p['CD1']<p['CD2']<=e<=p['EF1']<p['EF2']<=X[-1] or not X[0]*60<=p['start_s']<p['end_s']<=x[-1]:
            raise ValueError('检查三段基线、参考时刻及加热起止时间的顺序和范围')
        for name,lo,hi in [('AB',p['AB1'],s),('CD',s,e),('EF',e,p['EF2'])]:
            mask=(X>=p[name+'1'])&(X<=p[name+'2'])
            k,b,r=fit(X[mask],Y[mask])
            lines.append([name,lo,hi,k,b])
        def temp(i,t):return lines[i][3]*t+lines[i][4]
        ds,de=temp(1,s)-temp(0,s),temp(2,e)-temp(1,e)
        if de<=0:raise ValueError('校正后加热温升必须大于零')
        C=p['power_W']*(p['end_s']-p['start_s'])/de
        metrics={'H (kJ/mol)':-C*ds*p['M']/p['mass_g']/1000,'C (J/K)':C,'Salt dT (K)':ds,'Heating dT (K)':de}
        rows=[dict(time_s=t,temperature_C=v,time_min=u) for t,v,u in zip(x,y,X)]
        labels=['Time (min)','Temperature (deg C)']
    return dict(title=spec['title'],params=p,metrics=metrics,rows=rows,lines=lines,labels=labels,X=X.tolist(),Y=Y.tolist())

def picture(d):
    im=Image.new('RGB',(1280,650),'white')
    g=ImageDraw.Draw(im)
    f=ImageFont.load_default(size=22)
    x,y=d['X'],d['Y']
    l,h=min(x),max(x)
    ys=y+[k*t+b for _,a,z,k,b in d['lines'] for t in (a,z)]
    u,v=min(ys),max(ys)
    def pos(i,j):return 165+980*(i-l)/(h-l),525-430*(j-u)/(v-u)
    for i in range(5):
        a,b=l+(h-l)*i/4,u+(v-u)*i/4
        X,Y=pos(a,b)
        g.line((145,Y,1170,Y),'#dce6ec',2)
        g.text((135,Y),f'{b:.5g}','black',f,anchor='rm')
        g.text((X,562),f'{a:.5g}','black',f,anchor='mm')
    for a,b in zip(x,y):
        X,Y=pos(a,b)
        g.circle((X,Y),4 if len(x)>100 else 8,'#dc6b31')
    for name,a,z,k,b in d['lines']:
        g.line((pos(a,k*a+b),pos(z,k*z+b)),'#037b75',4)
    g.text((140,22),d['labels'][1],'black',f)
    g.text((650,610),d['labels'][0],'black',f,anchor='mm')
    buf=BytesIO()
    from annotations import annotated
    im=annotated(im,d)
    im.save(buf,'PNG')
    return buf.getvalue()

def document(d,img=None):
    doc=Document()
    doc.add_heading(d['title'],0)
    doc.add_paragraph('Name __________   Major __________   Exam No. __________')
    for h in ['Objectives','Principles','Apparatus and reagents','Procedures','Data analysis and results']:
        doc.add_heading(h,2)
        doc.add_paragraph('________________________________________')
    if img:
        doc.add_paragraph('    '.join(f'{k} = {v:.6g}' for k,v in d['metrics'].items()))
        doc.add_paragraph('    '.join(f'{k} = {v:g}' for k,v in d['params'].items()))
        doc.add_picture(BytesIO(img),width=Cm(15))
        for name,a,z,k,b in d['lines']:doc.add_paragraph(f'{name}    y = {k:.8g} x + ({b:.8g})')
    else:doc.add_paragraph('Record measurements in the CSV template and insert your graph here.')
    doc.add_heading('Discussion',2)
    doc.add_paragraph('Compare your result with a reference and explain possible errors.')
    buf=BytesIO()
    doc.save(buf)
    return buf.getvalue()

class Lab:
    def __init__(self,spec):self.spec=spec
    def experiment_get(self,h):
        op=h.path.split('/')[-1]
        if op=='example':return h.send(self.spec)
        if op=='template.csv':return h.send((','.join(self.spec['keys'])+'\r\n').encode(),'text/csv','template.csv')
        if op=='template.docx':return h.send(document(self.spec),'application/vnd.openxmlformats-officedocument.wordprocessingml.document','worksheet.docx')
        h.send_error(404)
    def experiment_post(self,h):
        try:
            op=h.path.split('/')[-1]
            n=int(h.headers.get('Content-Length',0))
            if not 0<n<=2000000 or h.headers.get_content_type()!='application/json':raise ValueError('请提交 2 MB 以内的 JSON')
            d=analyze(self.spec,json.loads(h.rfile.read(n)))
            if op=='analyze':return h.send(d)
            if op=='plot':return h.send(picture(d),'image/png')
            if op=='report':return h.send(document(d,picture(d)),'application/vnd.openxmlformats-officedocument.wordprocessingml.document','report.docx')
            if op=='csv':
                f=StringIO()
                w=csv.DictWriter(f,fieldnames=list(d['rows'][0]))
                w.writeheader()
                w.writerows(d['rows'])
                return h.send(f.getvalue().encode(),'text/csv','results.csv')
            if op=='origin':
                import local_origin
                host='127.0.0.1:'+str(h.server.server_port)
                if h.headers.get('Host')!=host or h.headers.get('Origin')!='http://'+host or h.headers.get('X-WaterLab')!='1':return h.send({'error':'请使用本机版'},status=403)
                return h.send(local_origin.export(d),'application/zip','Origin.zip')
            h.send_error(404)
        except (ValueError,KeyError,TypeError,OverflowError,ArithmeticError,np.linalg.LinAlgError) as err:
            h.send({'error':str(err) if isinstance(err,ValueError) else '数据不完整，请检查两列读数及参数'},status=400)
