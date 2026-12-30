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

def annotated(im,d,log=False):
    from PIL import Image,ImageFont,ImageDraw
    labels=captions(d,log)
    out=Image.new('RGB',(im.width,im.height+48*len(labels)+24),'white')
    out.paste(im)
    draw=ImageDraw.Draw(out)
    for i,label in enumerate(labels):
        for size in range(31,12,-1):
            try:font=ImageFont.truetype('arial.ttf',size)
            except OSError:font=ImageFont.load_default(size=size)
            if draw.textlength(label,font)<im.width-60:break
        draw.text((im.width/2,im.height+32+i*48),label,font=font,fill='#114458',anchor='mm')
    return out

def origin_label(layer,d,log=False):
    labels=captions(d,log)
    layer.lt_exec('legend -r;')
    legend=layer.label('legend')
    legend.text='\n'.join(labels)
    legend.set_float('fsize',14)
    low,high=layer.get_float('y.from'),layer.get_float('y.to')
    top=high+(high-low)*(.14+.08*len(labels))
    layer.set_ylim(low,top)
    left,right=layer.get_float('x.from'),layer.get_float('x.to')
    legend.set_float('x1',left+.98*(right-left))
    legend.set_float('y1',top-.025*(top-low))
