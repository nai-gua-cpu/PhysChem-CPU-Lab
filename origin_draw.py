import sys,contextlib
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
                layer.lt_exec('legend -r;')
                gp.save_fig(str(Path.cwd()/(name+'.png')),width=2400)
            op.save(str(Path.cwd()/'WaterLab.opju'))
            return 'OK'
        finally:
            op.exit()

