import os,sys,subprocess,threading,json,tomllib,csv
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
from report import report

lock=threading.Lock()
def runtime():
    if sys.platform!='win32':return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,'Origin.Application'):pass
    except OSError:return None
    if getattr(sys,'frozen',False):return sys.executable
    try:
        config=tomllib.loads((Path.home()/'.codex/config.toml').read_text(encoding='utf-8-sig'))
        exe=config['mcp_servers']['originpro']['command']
    except (OSError,ValueError,KeyError,TypeError):exe=''
    for path in [os.getenv('WATERLAB_ORIGIN_PYTHON',''),exe,sys.executable]:
        py=Path(path)
        if py.is_absolute() and py.is_file() and py.name.lower()=='python.exe':
            for base in [py.parent,py.parent.parent]:
                if all((base/'Lib/site-packages'/m).is_dir() for m in ('mcp','originpro')):return str(py)
    return None

def export(result):
    py=runtime()
    if not py:raise ValueError('未检测到 Origin 连接组件，请使用 Windows 本机版，或下载 CSV 在 Origin 中导入。')
    if not lock.acquire(False):raise ValueError('Origin 正在绘图，请稍后重试。')
    try:
        with TemporaryDirectory(prefix='WaterLab-') as temp:
            folder=Path(temp)
            script=Path(__file__).resolve().with_name('origin_bridge.py')
            args=[py,'--draw'] if getattr(sys,'frozen',False) else [py,str(script),'client']
            (folder/'job.json').write_text(json.dumps(result),encoding='utf8')
            proc=subprocess.run(args,cwd=temp,input=None if getattr(sys,'frozen',False) else json.dumps(result).encode(),
                stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=240,creationflags=subprocess.CREATE_NO_WINDOW)
            names=['Fit.png'] if 'lines' in result or result.get('glycine') else ['PT.png','Fit.png']
            if proc.returncode or not all((folder/n).is_file() for n in names+['WaterLab.opju']):
                print(proc.stderr[-1600:],file=sys.stderr)
                raise ValueError('Origin 未完成绘图，请确认 Origin 能正常打开并已激活，再重试。')
            images=[(folder/n).read_bytes() for n in names]
            from labs import document
            from glycine import report as gly_report
            (folder/'Report.docx').write_bytes(gly_report(result,images[0]) if result.get('glycine') else document(result,images[0]) if 'lines' in result else report(result,images))
            with (folder/'Data.csv').open('w',encoding='utf-8-sig',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(result['rows'][0]))
                writer.writeheader()
                writer.writerows(result['rows'])
            buf=BytesIO()
            with ZipFile(buf,'w',8) as z:
                for name in names+['WaterLab.opju','Report.docx','Data.csv']:
                    z.write(folder/name,'WaterLab/'+name)
            return buf.getvalue()
    except (OSError,subprocess.TimeoutExpired) as e:
        raise ValueError('连接超时或文件写入失败，请检查 Origin 状态后重试。') from e
    finally:lock.release()
