# PhysChem-CPU-Lab · Windows 单文件版

学生只需双击 PhysChem-CPU-Lab.exe。首页预填 11 组示例数据，录入自己的数据前点击清空，或直接导入文件。使用右上角退出按钮关闭服务。Origin 功能需要本机已授权且注册了 Origin.Application 的桌面版。下载后解压，双击 WaterLab.opju。没有 Origin 时可用普通图表和 Word 导出。

## 重建 EXE

在 Windows x64、Python 3.11 环境下从源码目录执行以下命令。

    python -m pip install -r requirements.txt pyinstaller==6.22.3 originpro==1.1.15 originext==1.2.6
    python -m PyInstaller --onefile --windowed --name PhysChem-CPU-Lab --icon logo.png --add-data "*.html;." --add-data "logo.png;." --add-data "example.csv;." --add-data "resin;resin" --collect-data docx --collect-all originpro --collect-all OriginExt --exclude-module pandas --exclude-module scipy app.py

EXE 在独立子进程调用 origin_draw.py，源码模式的 MCP 使用同一绘图函数。图标和网页使用提供的原图。
