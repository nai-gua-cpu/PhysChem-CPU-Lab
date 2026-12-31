import json,math,base64
from pathlib import Path
from io import BytesIO
from docx import Document
from docx.shared import Cm
from gly_data import sample

meta=dict(id='glycine',title='气相甘氨酸的理论研究',code='D',category='量子化学',description='比较 NE、TS 和 ZW 的热力学数据，绘制理论红外谱，逐峰核对振动模式。')
factor=627.5095*4.184

def analyze(d):
    def number(x):
        if type(x) not in (int,float) or not -1e7<x<1e7:raise ValueError('请输入有限数值')
        return x
    en=d['energies']
    if len(en)!=3 or any(len(r)!=2 for r in en):raise ValueError('按 NE、TS、ZW 输入三行 H 和 G')
    en=[[number(v) for v in r] for r in en]
    pairs=d['peaks']
    if not 1<=len(pairs)<=200:raise ValueError('需要 1 至 200 个峰')
    scale=number(d['scale'])
    if not 0<scale<=2:raise ValueError('缩放系数应在 0 至 2 之间')
    rows=[]
    for x,y in pairs:
        if number(x)<=0 or number(y)<0:raise ValueError('只接受正波数和非负强度')
        rows.append(dict(raw_cm1=x,scaled_cm1=x*scale,intensity_km_mol=y))
    return dict(glycine=True,rows=rows,energies=en,scale=scale,
        relative=[[(v-en[0][i])*factor for i,v in enumerate(row)] for row in en])

def report(d=None,image=None):
    doc=Document()
    doc.add_heading('19D   Gas-phase glycine',0)
    doc.add_paragraph('Name __________    Major __________    Exam No. __________')
    for title,text in [('Objectives','Compare structures and interpret computed infrared bands.'),('Principles','Describe the energy surface and frequency analysis.'),('Software and conditions','Software ______  Method ______  Basis ______  T ______  p ______'),('Structures and frequencies','Insert numbered NE, TS and ZW structures. Record the TS imaginary frequency and describe its motion.')]:
        doc.add_heading(title,2)
        doc.add_paragraph(text)
    def table(headers,rows):
        t=doc.add_table(rows=0,cols=len(headers));t.style='Table Grid'
        for row in [headers]+rows:
            for cell,v in zip(t.add_row().cells,row):cell.text=str(v)
    table(['Form','Bond / Å','Angle / °','Dihedral / °'],[[s,'','',''] for s in ['NE','TS','ZW']])
    doc.add_heading('Thermochemistry',2)
    doc.add_paragraph('H and G in Hartree. Relative values in kJ/mol referenced to NE.')
    table(['Form','H','G','ΔH','ΔG'],[[s]+(d['energies'][i]+[round(v,3) for v in d['relative'][i]] if d else ['']*4) for i,s in enumerate(['NE','TS','ZW'])])
    doc.add_page_break()
    doc.add_heading('Infrared spectra',1)
    doc.add_paragraph('Insert the experimental spectrum and state its source and sample phase.')
    if image:doc.add_picture(BytesIO(image),width=Cm(15))
    else:doc.add_paragraph('Insert the calculated spectrum and report the frequency scale factor.')
    if d:doc.add_paragraph('Frequency scale factor = '+str(d['scale']))
    table(['Group','Observed / cm⁻¹','Calculated / cm⁻¹','Mode'],[['']*4 for _ in range(7)])
    doc.add_heading('Discussion',2)
    doc.add_paragraph('Discuss phase, hydrogen bonding, stationary points and possible mode mixing.')
    f=BytesIO();doc.save(f);return f.getvalue()

def page():
    html=Path(__file__).with_name('glycine.html').read_text('utf8')
    return html.replace('LAB_LAYOUT_CSS',(Path(__file__).parent/'resin/layout.css').read_text('utf8')).replace('SAMPLE_JSON',json.dumps(sample)).replace('WORD_B64',base64.b64encode(report()).decode())

def experiment_get(h):
    op=h.path.split('/')[-1]
    if op=='example':return h.send(sample)
    if op=='template.docx':return h.send(report(),'application/vnd.openxmlformats-officedocument.wordprocessingml.document','Glycine.docx')
    h.send_error(404)

def experiment_post(h):
    try:
        size=int(h.headers.get('Content-Length',0))
        if not 0<size<=100000 or h.headers.get_content_type()!='application/json':raise ValueError()
        d=analyze(json.loads(h.rfile.read(size)))
        if h.path=='/api/v1/analyze':return h.send(d)
        if h.path=='/api/v1/origin':
            import local_origin
            host='127.0.0.1:'+str(h.server.server_port)
            if h.headers.get('Host')!=host or h.headers.get('Origin')!='http://'+host or h.headers.get('X-WaterLab')!='1':return h.send({'error':'仅限本机'},status=403)
            return h.send(local_origin.export(d),'application/zip','Glycine-Origin.zip')
        h.send_error(404)
    except (ValueError,TypeError,KeyError,RecursionError) as e:h.send({'error':str(e) or '检查输入格式'},status=400)
