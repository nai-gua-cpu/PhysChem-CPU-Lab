from pathlib import Path
import json,base64,sys
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src))
import labs,vapor_pressure as vp
dest=Path(sys.argv[1])
dest.mkdir(exist_ok=True,parents=True)
enc=lambda b:base64.b64encode(b).decode()
def lesson(name):
 s=(src/name).read_text('utf8')
 return json.JSONDecoder().raw_decode(s.split('const lesson=')[1])[0]
items=[lesson('vapor-pressure.html')]+lesson('lab.html')
specs=[dict(keys=['temperature_C','gauge_kPa','air_kPa'],rows=[[r[k] for k in ['temperature_C','gauge_kPa','air_kPa']] for r in vp.parse((src/'example.csv').read_bytes())],params={}),labs.acid,labs.heat]
data=[]
for i,spec in enumerate(specs):
 data.append(dict(**spec,notes=items[i],template=enc(vp.report() if not i else labs.document(spec))))
import glycine,adsorption
page=(src/'android/mobile.html').read_text('utf8')
(dest/'index.html').write_text(page.replace('QUIZ_HTML',enc((src/'quiz.html').read_bytes())).replace('LAB_PLOT_JS',(src/'resin/plot.js').read_text('utf8')).replace('RESIN_HTML',enc(adsorption.page().encode())).replace('GLY_HTML',enc(glycine.page().encode())).replace('LABS_JSON',json.dumps(data)).replace('LOGO_DATA',enc((src/'logo.png').read_bytes())),'utf8')
