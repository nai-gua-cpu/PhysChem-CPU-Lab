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

