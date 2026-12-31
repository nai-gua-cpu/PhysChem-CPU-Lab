"""Build macOS/Linux offline downloads from android/assets.py output.
python desktop_offline.py <assets-directory> <output-directory>
"""
import sys,tarfile,zipfile,io
from pathlib import Path
source,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
base='PhysChem-CPU-Lab-v0.7.0'
html=(source/'index.html').read_text('utf8').replace('<html lang="zh">','<html lang="zh"><title>PhysChem CPU Lab · 离线实验室</title>')
bridge="""<script>
const Mobile={
 save(name,b64){
 const link=document.createElement('a')
 const type=name.endsWith('.png')?'image/png':name.endsWith('.csv')?'text/csv':'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
 const blob=new Blob([Uint8Array.from(atob(b64),c=>c.charCodeAt(0))],{type})
 link.href=URL.createObjectURL(blob);link.download=name;document.body.appendChild(link)
 link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),60000)
 },
 pick(){
 const input=document.createElement('input');input.type='file';input.accept='.csv,.txt'
 input.onchange=()=>{
 const f=input.files[0];if(!f)return
 if(f.size>1000000){alert('文件超过 1 MB，请检查数据。');return}
 const r=new FileReader();r.onload=()=>receive(r.result.split(',')[1]);r.readAsDataURL(f)
 }
 input.click()
 }
}
</script>
<style>
@media(min-width:850px){main,header{max-width:1100px}nav{padding:28px}article,.item{padding:24px}#params{grid-template-columns:repeat(4,1fr)}canvas{max-width:900px;display:block;margin:auto}textarea{height:230px}}
button{cursor:pointer}button:hover{box-shadow:0 0 0 2px #6fbab0}
</style>"""
html=html.replace('<script>',bridge+'<script>',1).encode()
(out/(base+'-Offline.html')).write_bytes(html)
for system in ('macOS','Linux'):
    note=f'''PhysChem CPU Lab | {system}
解压后双击 PhysChem-CPU-Lab.html，在浏览器中离线打开。
若打开的是文本编辑器，请右键选择浏览器打开。
从实验目录进入预习、数据处理或报告与模板。CSV 使用 UTF-8 编码，可先下载模板查看列顺序。
关闭或刷新页面前请导出数据。需要可编辑的 Origin 工程时，请把原始 CSV 导入 Windows 版。
'''
    with zipfile.ZipFile(out/(base+'-'+system+'.zip'),'w',8) as z:
        z.writestr('PhysChem-CPU-Lab.html',html)
        z.writestr('使用说明.txt',note.encode())
control=b"""Package: physchem-cpu-lab
Version: 0.7.0
Section: education
Priority: optional
Architecture: all
Maintainer: PhysChem CPU Lab <nai-gua-cpu@users.noreply.github.com>
Depends: xdg-utils
Description: Offline physical chemistry labs for a desktop browser
"""
desktop=b"""[Desktop Entry]
Type=Application
Name=PhysChem CPU Lab
Name[zh_CN]=PhysChem CPU Lab - \xe7\x89\xa9\xe7\x90\x86\xe5\x8c\x96\xe5\xad\xa6\xe5\xae\x9e\xe9\xaa\x8c
Exec=xdg-open /usr/share/physchem-cpu-lab/index.html
Icon=/usr/share/physchem-cpu-lab/logo.png
Terminal=false
Categories=Education;Science;Chemistry;
"""
def archive(files):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode='w:gz',format=tarfile.USTAR_FORMAT) as t:
        for path,data in files.items():
            info=tarfile.TarInfo('./'+path)
            info.size=len(data)
            info.mode=0o644
            t.addfile(info,io.BytesIO(data))
    return b.getvalue()
files={'usr/share/physchem-cpu-lab/index.html':html,'usr/share/physchem-cpu-lab/logo.png':Path(__file__).with_name('logo.png').read_bytes(),'usr/share/applications/physchem-cpu-lab.desktop':desktop}
with (out/(base+'-Linux-all.deb')).open('wb') as f:
    f.write(b'!<arch>\n')
    for name,data in [('debian-binary',b'2.0\n'),('control.tar.gz',archive({'control':control})),('data.tar.gz',archive(files))]:
        f.write(f'{name:<16}{0:<12}{0:<6}{0:<6}{"100644":<8}{len(data):<10}`\n'.encode())
        f.write(data)
        if len(data)%2:f.write(b'\n')

