from io import BytesIO
from docx import Document
from docx.shared import Pt, Cm
from PIL import Image,ImageDraw,ImageFont

def graph(result,linear):
    im=Image.new('RGB',(1200,560),'white')
    draw=ImageDraw.Draw(im)
    font=ImageFont.load_default(size=23)
    x,y=('invT','lnP') if linear else ('T_K','P_kPa')
    points=[(r[x],r[y]) for r in result['rows']]
    lo,hi=min(p[0] for p in points),max(p[0] for p in points)
    a,b,c=result['quadratic']
    curve=[]
    for i in range(201):
        t=lo+(hi-lo)*i/200
        curve.append((t,result['slope_K']*t+result['intercept'] if linear else a+b*t+c*t*t))
    low,high=min(p[1] for p in points+curve),max(p[1] for p in points+curve)
    def xy(t,p):
        return (160+930*(t-lo)/(hi-lo),455-370*(p-low)/(high-low))
    for i in range(5):
        t,p=lo+(hi-lo)*i/4,low+(high-low)*i/4
        X,Y=xy(t,p)
        draw.line((135,Y,1110,Y),'#dbe4eb',2)
        draw.text((115,Y),f'{p:.3f}','black',font,anchor='rm')
        draw.text((X,492),f'{t:.6f}' if linear else f'{t:.2f}','black',font,anchor='mm')
    draw.text((135,22),'ln(P/kPa)' if linear else 'P / kPa','black',font)
    draw.text((620,538),'1/T (1/K)' if linear else 'T / K','black',font,anchor='mm')
    draw.line([xy(*p) for p in curve],'#08786d',5)
    for p in points:
        X,Y=xy(*p)
        draw.ellipse((X-8,Y-8,X+8,Y+8),'#e57931')
    f=BytesIO()
    from annotations import annotated
    im=annotated(im,result,linear)
    im.save(f,'PNG')
    return f.getvalue()

def report(result=None,images=None):
    doc=Document()
    s=doc.sections[0]
    s.page_width,s.page_height=Cm(21),Cm(29.7)
    s.left_margin=s.right_margin=s.top_margin=s.bottom_margin=Cm(1.8)
    doc.styles['Normal'].font.size=Pt(11)
    s.header.paragraphs[0].text='WATER LAB     /     04B                                     Student worksheet     •     Practice edition'
    doc.add_heading('Vapor Pressure of Pure Water',0)
    doc.add_paragraph('Name __________________    Major __________________    Exam No. ______________')
    for n,(title,hint) in enumerate([
        ('Objectives','Which relationship will you measure? Which quantity will you derive?'),
        ('Principles','State the assumptions behind ln(P/kPa) = −ΔHᵥₐₚ/(RT) + b. Explain the slope.'),
        ('Apparatus and reagents','Identify the instruments, their resolution and the sample.'),
        ('Procedures','Describe how you checked the apparatus and identified stable boiling.')],1):
        doc.add_heading(f'{n}. {title}',1)
        doc.add_paragraph(hint+'\n'+'_'*79+'\n'+'_'*79)
    doc.add_page_break()
    doc.add_heading('5. Data analysis and results',1)
    doc.add_paragraph('Atmospheric endpoint __________    Boiling point __________    Corrections __________')
    doc.add_paragraph('P = Pₐᵢᵣ + Δp     •     T/K = t/°C + 273.15     •     No instrument correction applied')
    table=doc.add_table(rows=1,cols=7)
    table.style='Table Grid'
    for cell,h in zip(table.rows[0].cells,['t / °C','Δp / kPa','Air / kPa','T / K','P / kPa','ln(P/kPa)','1/T / K⁻¹']):
        cell.text=h
    for r in result['rows'] if result else [None]*11:
        for j,(cell,v) in enumerate(zip(table.add_row().cells,r.values() if r else ['']*7)):
            cell.text=format(v,('.2f' if j<5 else '.5f' if j==5 else '.8f')) if r else ''
            cell.paragraphs[0].runs[0].font.size=Pt(9)
    doc.add_paragraph('Show one conversion here __________________________________________________')
    if result: doc.add_page_break()
    for i,label in enumerate(['Pressure vs. absolute temperature','Clausius–Clapeyron plot']):
        doc.add_heading(label,2)
        if result: doc.add_picture(BytesIO(images[i] if images else graph(result,i)),width=Cm(13))
        else: doc.add_paragraph('[Insert plot here]')
    doc.add_paragraph('ΔHᵥₐₚ = −R × slope     (R = 8.314 J mol⁻¹ K⁻¹)')
    doc.add_paragraph(('Slope = %.4f K     R² = %.7f     ΔH = %.2f kJ/mol     Regression SE = %.2f kJ/mol' % tuple(result[k] for k in ['slope_K','r2','enthalpy_kJ_mol','se_kJ_mol'])) if result else 'Slope __________     R² __________     ΔH __________ kJ/mol')
    doc.add_heading('6. Discussions',1)
    doc.add_paragraph('Explain deviations using your observations. Distinguish scatter from systematic bias.')
    buf=BytesIO()
    doc.save(buf)
    return buf.getvalue()
