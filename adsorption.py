import base64
import csv
import io
import json
import math
from pathlib import Path
from docx import Document

meta = dict(id='adsorption', code='E', category='吸附动力学',
            title='大孔树脂吸附动力学', description='由吸光度求吸附量，比较准二级模型与颗粒内扩散模型。')
root = Path(__file__).parent / 'resin'


def read(name):
    with (root / name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def example():
    std = read('standard_curve.csv')
    rows = read('adsorption_kinetics_raw_and_corrected.csv')
    return dict(params=[.018, .010, 100, .1033, 1.01, .2066, .99],
                standard=[[float(r['concentration_g_L']), float(r['absorbance_raw'])] for r in std],
                series=[[[float(r['time_min']), float(r['absorbance_raw'])]
                         for r in rows if r['sample'].startswith(prefix)] for prefix in ('C1','C2')])


def fit(x, y, nonlinear=False):
    avg = lambda v: sum(v)/len(v)
    mx, my = avg(x), avg(y)
    ss = sum((v-my)**2 for v in y)
    if not ss or max(x)==min(x):
        raise ValueError
    if nonlinear:
        # For fixed b = k2*qe, least squares gives qe directly.
        def cost(log_b):
            b = math.exp(log_b)
            z = [b*t/(1+b*t) for t in x]
            qe = sum(u*v for u,v in zip(z,y))/sum(u*u for u in z)
            return sum((qe*u-v)**2 for u,v in zip(z,y)), qe
        lo, hi = -20, 20
        for _ in range(90):
            l, r = (2*lo+hi)/3, (lo+2*hi)/3
            if cost(l)[0]<cost(r)[0]:
                hi = r
            else:
                lo = l
        if abs(lo)>19.999:
            raise ValueError
        err, qe = cost(lo)
        return dict(qe=qe, k2=math.exp(lo)/qe, r2=1-err/ss)
    slope = sum((u-mx)*(v-my) for u,v in zip(x,y))/sum((u-mx)**2 for u in x)
    intercept = my-slope*mx
    err = sum((slope*u+intercept-v)**2 for u,v in zip(x,y))
    return dict(slope=slope, intercept=intercept, r2=1-err/ss)


def analyze(d):
    p, std, groups = d['params'], d['standard'], d['series']
    if not all(isinstance(v,list) for v in (p,std,groups)) or len(p)!=7 or len(groups)!=2:
        raise ValueError
    values = p.copy()
    for rows in [std,*groups]:
        if not isinstance(rows,list) or not 3<=len(rows)<=500:
            raise ValueError
        for x,y in rows:
            values.extend([x,y])
    if any(type(v) not in (int,float) or not 0<=v<=1e6 for v in values) or min(p[2:])<=0:
        raise ValueError
    xs = [x for x,_ in std]
    cal = fit(xs,[y-p[0] for _,y in std])
    if cal['slope']<=0:
        raise ValueError
    out = []
    for i,rows in enumerate(groups):
        c0,m = p[3+2*i:5+2*i]
        t = [x for x,_ in rows]
        c = [(a-p[1]-cal['intercept'])/cal['slope'] for _,a in rows]
        q = [(c0-v)*p[2]/m for v in c]
        if min(t+q)<=0 or min(c)<0:
            raise ValueError
        linear = fit(t,[x/y for x,y in zip(t,q)])
        a,b = linear['intercept'],linear['slope']
        if min(a,b)<=0:
            raise ValueError
        linear.update(qe=1/b,k2=b*b/a)
        out.append(dict(time=t, concentration=c, qt=q,
                        extrapolated=[not min(xs)<=v<=max(xs) for v in c],
                        linear=linear, nonlinear=fit(t,q,True),
                        diffusion=fit([math.sqrt(x) for x in t],q)))
    result = dict(calibration=cal, series=out)
    json.dumps(result,allow_nan=False)
    return result


def template():
    doc = Document()
    doc.add_heading(meta['title'],0)
    doc.add_paragraph('姓名 __________  班级 __________  日期 __________')
    for heading, prompt in [('目的与原理','说明标准曲线、物料衡算与两种动力学模型的关系。'),
                            ('实验条件','记录树脂质量、初始浓度、体积、两种空白及取样方式。'),
                            ('数据处理','插入标准曲线和各组拟合图，标注外推点。'),
                            ('结果讨论','比较两种拟合的残差与参数，讨论颗粒内扩散截距和取样误差。')]:
        doc.add_heading(heading,1)
        doc.add_paragraph(prompt+'\n')
        if heading=='数据处理':
            table=doc.add_table(rows=21,cols=6)
            table.style='Table Grid'
            for cell,label in zip(table.rows[0].cells,['组别','t / min','原始 A','校正 A','Ct / g L⁻¹','qt / mg g⁻¹']):
                cell.text=label
    buf=io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def page():
    enc=lambda b: base64.b64encode(b).decode()
    html=(root/'lesson.html').read_text('utf8')
    return html.replace('LAB_PLOT_JS',(root/'plot.js').read_text('utf8')).replace('LAB_LAYOUT_CSS',(root/'layout.css').read_text('utf8')).replace('SAMPLE_JSON',json.dumps(example())).replace('DOC_B64',enc(template())).replace(
        'FIGURES_JSON',json.dumps([enc(f.read_bytes()) for f in sorted(root.glob('Figure*.png'))]))


def experiment_get(h):
    if h.path=='/api/v1/example':
        return h.send(example())
    if h.path=='/api/v1/template.docx':
        return h.send(template(),'application/vnd.openxmlformats-officedocument.wordprocessingml.document','D101.docx')
    h.send_error(404)


def experiment_post(h):
    if h.path!='/api/v1/analyze':
        return h.send_error(404)
    try:
        n=int(h.headers.get('Content-Length',0))
        if not 0<n<=100000 or h.headers.get_content_type()!='application/json':
            raise ValueError
        return h.send(analyze(json.loads(h.rfile.read(n))))
    except (ValueError,KeyError,TypeError,ArithmeticError,RecursionError):
        h.send({'error':'请检查标准曲线、时间、浓度、质量和拟合范围'},status=400)
