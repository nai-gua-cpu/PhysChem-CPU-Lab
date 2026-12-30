"""Fit annotations shared by the local image renderer and Origin."""
from math import sqrt,copysign

def linear(form,k,b,r):
    stats='r undefined' if r is None else f'r = {r:.6f}    R² = {r*r:.6f}'
    return f'{form[0]} = {k:.7g} {form[1]} {b:+.7g}     {stats}'

def captions(d,log=False):
    if 'lines' not in d:
        if log:
            r=copysign(sqrt(max(0,d['r2'])),d['slope_K'])
            return [linear(('ln(P/kPa)','/ T'),d['slope_K'],d['intercept'],r)]
        a,b,c=d['quadratic']
        obs=[row['P_kPa'] for row in d['rows']]
        mean=sum(obs)/len(obs)
        loss=sum((row['P_kPa']-a-b*row['T_K']-c*row['T_K']**2)**2 for row in d['rows'])
        r2=1-loss/sum((v-mean)**2 for v in obs)
        return [f'P = {c:.8g} T² {b:+.8g} T {a:+.8g}     R² = {r2:.6f}']
    if len(d['lines'])==1:
        _,_,_,k,b=d['lines'][0]
        return [linear(('1/Λ','(cΛ)'),k,b,d['metrics']['Pearson r'])]
    out=[]
    for n,a,z,k,b in d['lines']:
        p=d['params']
        pts=[(x,y) for x,y in zip(d['X'],d['Y']) if p[n+'1']<=x<=p[n+'2']]
        mean=sum(y for x,y in pts)/len(pts)
        total=sum((y-mean)**2 for x,y in pts)
        loss=sum((y-k*x-b)**2 for x,y in pts)
        r=copysign(sqrt(max(0,1-loss/total)),k) if total else None
        out.append(n+'   '+linear(('T','t'),k,b,r))
    return out

def table(d,log):
    cap=captions(d,log)[0]
    if 'lines' in d:
        _,_,_,k,b=d['lines'][0]
        model='1/Λ = a + b(cΛ)'
        params=[('Intercept a',f'{b:.7g}'),('Slope b',f'{k:.8g}')]
    elif log:
        model='ln(P/kPa) = b + k/T'
        params=[('Intercept b',f"{d['intercept']:.7g}"),('Slope k (K)',f"{d['slope_K']:.8g}")]
    else:
        model='P = a + bT + cT²'
        params=[(n,f'{v:.9g}') for n,v in zip(['a (kPa)','b (kPa/K)','c (kPa/K²)'],d['quadratic'])]
    if 'r = ' in cap:params.append(('Pearson r',cap.split('r = ')[1].split()[0]))
    params.append(('R²',cap.split('R² = ')[-1]))
    if log:params.append(('ΔH (kJ/mol)',f"{d['enthalpy_kJ_mol']:.2f}"))
    return [('Parameter','Value'),('Model',model),('Observations',str(len(d['rows'])))]+params

def guides(d):
    for i,key in enumerate(['salt_min','elec_min']):
        x=d['params'][key]
        yield x,[line[3]*x+line[4] for line in d['lines'][i:i+2]]

def render(d,log=False):
    from PIL import Image,ImageDraw,ImageFont
    from io import BytesIO
    heat=len(d.get('lines',[]))==3
    if 'lines' in d:
        x,y=d['X'],d['Y']
        curves=[[(a,k*a+b),(z,k*z+b)] for n,a,z,k,b in d['lines']]
        xl,yl=d['labels']
        if not heat:xl,yl='Concentration-scaled conductivity, cΛ (S m²/L)','Reciprocal molar conductivity, 1/Λ (mol/(S m²))'
    else:
        x=[r['invT' if log else 'T_K'] for r in d['rows']]
        y=[r['lnP' if log else 'P_kPa'] for r in d['rows']]
        xl,yl=('Reciprocal absolute temperature  1/T (K⁻¹)','Logarithmic vapor pressure  ln(P/kPa)') if log else ('Water temperature  T (K)','Absolute vapor pressure  P (kPa)')
        a,b,c=d['quadratic']
        grid=[min(x)+(max(x)-min(x))*i/200 for i in range(201)]
        curves=[[(t,d['slope_K']*t+d['intercept'] if log else a+b*t+c*t*t) for t in grid]]
    im=Image.new('RGB',(2200,1580),'white')
    g=ImageDraw.Draw(im)
    def txt(X,Y,s,size=43,anchor='mm'):
        try:f=ImageFont.truetype('arial.ttf' if heat else 'times.ttf',size)
        except OSError:f=ImageFont.load_default(size=size)
        g.text((X,Y),s,'black',font=f,anchor=anchor)
    l,r,t,b=290,2070,125,1300
    a,z=min(x),max(x)
    ys=list(y)+[p[1] for curve in curves for p in curve]
    u,v=min(ys),max(ys)
    dx,dy=z-a,v-u
    a-=dx*.085;z+=dx*.085;u-=dy*.11;v+=dy*(.38 if heat else .20)
    def xy(i,j):return l+(i-a)/(z-a)*(r-l),b-(j-u)/(v-u)*(b-t)
    g.rectangle((l,t,r,b),outline='black',width=3)
    def ticks(first,last):
        import math
        unit=10**math.floor(math.log10((last-first)/6))
        step=min([unit*k for k in (1,1.5,2,2.5,3,4,5,6,8,10)],key=lambda v:abs((last-first)/v-6))
        for i in range(math.ceil(first/step),math.floor(last/step)+1):
            yield i*step
    if heat and min(x)>=0:a=0
    for val in ticks(a,z):
        X=xy(val,u)[0]
        g.line((X,b,X,b+18),'black',3)
        txt(X,b+54,f'{val:.6g}',38)
    for val in ticks(u,v):
        Y=xy(a,val)[1]
        g.line((l-18,Y,l,Y),'black',3)
        txt(l-28,Y,f'{val:.6g}',38,'rm')
    txt((l+r)/2,1440,xl,50)
    im=im.rotate(-90,expand=True)
    g=ImageDraw.Draw(im)
    txt(im.width-(b+t)/2,65,yl,48)
    im=im.rotate(90,expand=True)
    g=ImageDraw.Draw(im)
    for i,j in zip(x,y):
        X,Y=xy(i,j)
        if heat:g.circle((X,Y),4,outline='black',width=1)
        else:g.rectangle((X-12,Y-12,X+12,Y+12),'#20394e')
    def dashed(p,q):
        for n in range(0,60,2):
            g.line([tuple(k+(h-k)*i/60 for k,h in zip(p,q)) for i in (n,n+1)],'black',3)
    for curve in curves:
        pts=[xy(*p) for p in curve]
        if heat:dashed(*pts)
        else:g.line(pts,'#dc4517',5)
    if heat:
        for i,(time,ends) in enumerate(guides(d)):
            p,q=[xy(time,h) for h in ends]
            dashed(p,q)
            for pt in [p,q]:g.circle(pt,9,'white','black',2)
            X=p[0]-38;Y=(p[1]+q[1])/2
            txt(X,Y,f'ΔT = {ends[1]-ends[0]:+.3f} °C',34,'rm')
            txt(X,Y+47,f't = {time:g} min',34,'rm')
        for i,line in enumerate(captions(d)):txt(l+45,t+50+i*54,line,36,'lm')
    else:
        rows=table(d,log)
        X,Y=(r-854 if log else l+48),t+34
        for j,(name,val) in enumerate(rows):
            g.rectangle((X,Y+j*48,X+810,Y+(j+1)*48),fill='white',outline='black',width=2)
            g.line((X+350,Y+j*48,X+350,Y+(j+1)*48),'black',2)
            txt(X+12,Y+j*48+24,name,35,'lm')
            txt(X+364,Y+j*48+24,val,35,'lm')
        X=l+220 if log else r-600
        g.rectangle((X-12,b-225,X+12,b-201),'#20394e')
        txt(X+65,b-213,'Measured data',42,'lm')
        g.line((X-47,b-155,X+47,b-155),'#dc4517',5)
        txt(X+65,b-155,'Linear fit' if log or 'lines' in d else 'Quadratic fit',42,'lm')
    buf=BytesIO()
    im.save(buf,'PNG')
    return buf.getvalue()

def origin_label(layer,d,log=False):
    import originpro as op
    heat=len(d.get('lines',[]))==3
    plots=layer.plot_list()
    dots=plots[0] if 'lines' in d else plots[1]
    dots.color='#000000' if heat else '#20394E'
    dots.symbol_kind=2 if heat else 1
    dots.symbol_size=2.2 if heat else 8
    if heat:dots.symbol_interior=1
    for line in (plots[1:] if 'lines' in d else plots[:1]):
        line.color='#000000' if heat else '#DC4517'
        line.set_float('linewidth',1 if heat else 1.6)
        if heat:line.set_cmd('-d 1','-w 500','-l 1')
    font='Arial' if heat else 'Times New Roman'
    layer.lt_exec(f'layer.x.label.font=font({font}); layer.y.label.font=font({font}); layer.x.label.pt=14; layer.y.label.pt=14; layer.x2.showaxes=1; layer.y2.showaxes=1;')
    layer.lt_exec('label -r legend;')
    lo,hi=layer.get_float('y.from'),layer.get_float('y.to')
    left,right=layer.get_float('x.from'),layer.get_float('x.to')
    def label(text,x,y,size):
        lb=layer.add_label(text.replace(r'\n','\n'),x,y)
        lb.set_int('font',op.lt_int('font('+font+')'))
        lb.set_float('fsize',size)
        lb.set_float('x1',x)
        lb.set_float('y1',y)
    curves=op.new_book('w',lname='Figure guides')[0]
    layer.set_xlim(left,right)
    top=hi+(hi-lo)*(.24 if heat else .10)
    layer.set_ylim(lo,top)
    dx,dy=right-left,top-lo
    def rule(j,xs,ys,dash=False):
        curves.from_list(2*j,xs,axis='X')
        curves.from_list(2*j+1,ys,axis='Y')
        p=layer.add_plot(curves,2*j+1,2*j,type='l')
        p.color='#222222'
        p.set_float('linewidth',.65)
        if dash:p.set_cmd('-d 1','-w 500','-l 1')
    if heat:
        for i,(time,ends) in enumerate(guides(d)):
            rule(i,[time,time],ends,True)
            label(f'ΔT = {ends[1]-ends[0]:+.3f} °C\\nt = {time:g} min',time-.28*dx,sum(ends)/2,12)
        for i,s in enumerate(captions(d)):label(s,left+.03*dx,top-(.025+i*.052)*dy,12)
    else:
        rows=table(d,log)
        x=left+(.515 if log else .025)*dx
        y=top-.024*dy
        w,h=.46*dx,.043*dy
        for j in range(len(rows)+1):rule(j,[x,x+w],[y-h*j]*2)
        for j,f in enumerate([0,.43,1]):rule(len(rows)+1+j,[x+w*f]*2,[y,y-h*len(rows)])
        for i,row in enumerate(rows):
            for j,s in enumerate(row):label(s,x+(.012+.43*j)*w,y-h*(i+.03),10)
        key=r'\l(2) Measured data\n\l(1) ' if 'lines' not in d else r'\l(1) Measured data\n\l(2) '
        label(key+('Linear fit' if log or 'lines' in d else 'Quadratic fit'),left+(.1 if log else .64)*dx,lo+.19*dy,13)
    layer.set_xlim(left,right)
    layer.set_ylim(lo,top)
    layer.lt_exec('label -r legend;')
