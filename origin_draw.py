import sys,contextlib
from annotations import origin_label
from pathlib import Path
def draw(result):
    with contextlib.redirect_stdout(sys.stderr):
        import originpro as op
        op.set_show(False)
        try:
            rows=result['rows']
            book=op.new_book('w',lname='Water Lab')
            data=book[0]
            data.name='Measurements'
            if result.get('glycine'):
                for i,key in enumerate(rows[0]):
                    data.from_list(i,[r[key] for r in rows],lname=key,axis='Y' if i==2 else 'X')
                gp=op.new_graph(lname='Glycine IR',template='line')
                layer=gp[0]
                sticks=book.add_sheet('IR sticks')
                pts=[(r['scaled_cm1'],y) for r in sorted(rows,key=lambda r:r['scaled_cm1']) for y in [0,r['intensity_km_mol'],0]]
                sticks.from_list(0,[v[0] for v in pts],lname='Wavenumber',axis='X')
                sticks.from_list(1,[v[1] for v in pts],lname='IR intensity',axis='Y')
                curve=layer.add_plot(sticks,1,0,type='l')
                curve.color='#20394e'
                layer.axis('x').title='Wavenumber (1/cm)'
                layer.axis('y').title='IR intensity (km/mol)'
                layer.rescale()
                layer.set_xlim(max(v[0] for v in pts)*1.04,0)
                layer.lt_exec('label -r legend;')
                gp.save_fig(str(Path.cwd()/'Fit.png'),width=2400)
                op.save(str(Path.cwd()/'WaterLab.opju'))
                return 'OK'
            if 'lines' in result:
                xl,yl=result['labels']
                data.from_list(0,result['X'],lname=xl,axis='X')
                data.from_list(1,result['Y'],lname=yl,axis='Y')
                for col,key in enumerate(rows[0],2):
                    data.from_list(col,[r[key] for r in rows],lname=key)
                curves=book.add_sheet('Fits')
                gp=op.new_graph(lname='Analysis',template='line')
                layer=gp[0]
                dots=layer.add_plot(data,1,0,type='s')
                dots.color='#d65d26'
                dots.symbol_size=3 if len(rows)>100 else 9
                for i,(name,a,z,k,b) in enumerate(result['lines']):
                    curves.from_list(i*2,[a,z],lname=xl,axis='X')
                    curves.from_list(i*2+1,[a*k+b,z*k+b],lname=name,axis='Y')
                    line=layer.add_plot(curves,i*2+1,i*2,type='l')
                    line.color='#08796e'
                    line.set_float('linewidth',2.5)
                layer.axis('x').title=xl
                layer.axis('y').title=yl
                layer.rescale()
                origin_label(layer,result)
                gp.save_fig(str(Path.cwd()/'Fit.png'),width=2400)
                op.save(str(Path.cwd()/'WaterLab.opju'))
                return 'OK'
            for j,k in enumerate(['T_K','P_kPa','invT','lnP','temperature_C','gauge_kPa','air_kPa']):
                data.from_list(j,[float(r[k]) for r in rows],lname=['Temperature','Pressure','Reciprocal T','ln(P/kPa)','Reading','Gauge','Atmosphere'][j],axis='X' if j in [0,2] else 'Y')
            curves=book.add_sheet('Fits')
            a,b,c=map(float,result['quadratic'])
            k,h=float(result['slope_K']),float(result['intercept'])
            for j,(key,name,xlabel,ylabel) in enumerate([
                ('T_K','PT','Temperature (K)','Pressure (kPa)'),
                ('invT','Fit','Reciprocal temperature (1/K)','ln(P/kPa)')]):
                xs=[float(r[key]) for r in rows]
                grid=[min(xs)+(max(xs)-min(xs))*i/200 for i in range(201)]
                ys=[k*x+h if j else a+b*x+c*x*x for x in grid]
                curves.from_list(2*j,grid,lname=xlabel,axis='X')
                curves.from_list(2*j+1,ys,lname='Linear fit' if j else 'Quadratic fit',axis='Y')
                gp=op.new_graph(lname=name,template='line')
                layer=gp[0]
                line=layer.add_plot(curves,2*j+1,2*j,type='l')
                line.color='#08796e'
                line.set_float('linewidth',2.5)
                dots=layer.add_plot(data,2*j+1,2*j,type='s')
                dots.color='#d65d26'
                dots.symbol_size=9
                layer.axis('x').title=xlabel
                layer.axis('y').title=ylabel
                layer.rescale()
                origin_label(layer,result,j==1)
                gp.save_fig(str(Path.cwd()/(name+'.png')),width=2400)
            op.save(str(Path.cwd()/'WaterLab.opju'))
            return 'OK'
        finally:
            op.exit()

