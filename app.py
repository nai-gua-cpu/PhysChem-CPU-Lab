import sys,threading,webbrowser,json
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from vapor_pressure import VaporPressure,root

experiments=[
    dict(id='vapor-pressure',code='B',category='热力学',title='纯水饱和蒸气压测定',
         description='从不同压力下的沸点出发，用 Clausius–Clapeyron 方程求平均摩尔汽化焓。')
]

modules={'vapor-pressure':VaporPressure}

import labs,glycine,adsorption
experiments.append(glycine.meta)
modules["glycine"]=glycine
experiments.extend(labs.catalog)
experiments.append(adsorption.meta)
experiments.sort(key=lambda item:item["code"])
modules['adsorption']=adsorption
modules.update({'acetic-acid':labs.Lab(labs.acid),'heat-of-solution':labs.Lab(labs.heat)})

class Handler(BaseHTTPRequestHandler):
    send=VaporPressure.send
    log_message=VaporPressure.log_message
    def do_GET(self):
        path=self.path.split('?')[0]
        if path.rstrip('/')=='/quiz':return self.send((root/'quiz.html').read_bytes(),'text/html;charset=utf-8')
        if path=='/':return self.send((root/'index.html').read_bytes(),'text/html;charset=utf-8')
        if path=='/api/v1/experiments':return self.send(experiments)
        if path.rstrip('/')=='/experiments/glycine':return self.send(glycine.page().encode(),'text/html;charset=utf-8')
        if path.rstrip('/')=='/experiments/adsorption':return self.send(adsorption.page().encode(),'text/html;charset=utf-8')
        for item in experiments:
            if path.rstrip('/')=='/experiments/'+item['id']:
                page='vapor-pressure.html' if item['id']=='vapor-pressure' else 'lab.html'
                return self.send((root/page).read_bytes().replace(b'__TITLE__',item['title'].encode()),'text/html;charset=utf-8')
        self.route('GET')
    def do_POST(self):
        self.route('POST')
    def route(self,method):
        prefix='/api/v1/experiments/'
        module=VaporPressure
        if self.path.startswith(prefix):
            slug,_,op=self.path[len(prefix):].partition('/')
            if slug not in modules:return self.send_error(404)
            module=modules[slug]
            self.path='/api/v1/'+op
        if method=='GET':module.experiment_get(self)
        else:module.experiment_post(self)

if __name__=='__main__':
    if getattr(sys,'frozen',False):
        import os
        if sys.argv[1:]==['--draw']:
            from origin_draw import draw
            draw(json.loads(Path('job.json').read_bytes()))
            sys.exit()
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        webbrowser.open(f'http://127.0.0.1:{server.server_port}/')
        server.serve_forever()
        sys.exit()
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8765
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    url=f'http://127.0.0.1:{port}/'
    print(url,flush=True)
    if '--open' in sys.argv:threading.Timer(.5,webbrowser.open,args=[url]).start()
    server.serve_forever()
