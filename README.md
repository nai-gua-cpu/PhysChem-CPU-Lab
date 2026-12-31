# PhysChem-CPU-Lab

在 [下载页](https://github.com/nai-gua-cpu/PhysChem-CPU-Lab/releases/tag/v0.7.0) 选择系统对应的文件。Mac 下载 macOS.zip，Linux 下载 Linux.zip，解压后用浏览器打开 PhysChem-CPU-Lab.html。Ubuntu、Debian 可选 Linux-all.deb。安卓下载 APK。离线版支持 A–E 五个实验和 10 道单选题、CSV、图表、Word 空白模板，关闭页面前记得导出。Origin 工程和带结果的 Word 草稿由 Windows 版生成。

构建离线版时，安装 requirements.txt 中的依赖，在仓库根目录依次运行 `python android/assets.py build/assets` 和 `python desktop_offline.py build/assets dist`。

物理化学实验学习平台。打开首页选择实验，可预习、处理数据、获取模板和导出报告。

Windows 64 位用户直接从 [Releases](https://github.com/nai-gua-cpu/PhysChem-CPU-Lab/releases) 下载 EXE，双击打开，无需安装 Python。使用 Origin 绘图需要本机已激活的 Origin。退出时点击网页右上角的退出按钮。

## 实验目录

| 实验 | 网页 | API 前缀 |
| --- | --- | --- |
| A 醋酸电离常数测定 | /experiments/acetic-acid | /api/v1/experiments/acetic-acid/ |
| B 纯水饱和蒸气压测定 | /experiments/vapor-pressure | /api/v1/experiments/vapor-pressure/ |
| C 硝酸钾溶解热测定 | /experiments/heat-of-solution | /api/v1/experiments/heat-of-solution/ |
| D 气相甘氨酸的理论研究 | /experiments/glycine | /api/v1/experiments/glycine/ |
| E 大孔树脂吸附动力学 | /experiments/adsorption | /api/v1/experiments/adsorption/ |

05 和 C3 支持按模板导入 CSV 或从 Excel 粘贴两列数字。05 使用连续二倍稀释的完整浓度。C3 使用手动指定的雷诺校正时刻，示例取报告显示的 12.77 和 32.12 min。请根据自己的曲线调整。两项实验的 Word 模板均为学习版。

GET /api/v1/experiments 返回实验目录。原有 /api/v1/analyze 等接口继续服务 04B。完整说明见运行后的 /docs。

## 新增实验

使用独立的英文 id 创建同名 HTML 和独立 Python 处理模块。参考 vapor_pressure.py 实现 experiment_get 和 experiment_post，使用独立的数据文件、计算函数和模板。在 app.py 的 experiments 和 modules 注册后首页自动显示。打包时将新增资源加入 BUILD.md 中的命令。

## 源码开发
## 本机 Origin 绘图

原电脑双击 start.cmd。其他 Windows 电脑请先安装 64 位 Python 3.12（含 py 启动器）并打开一次已授权的 Origin。解压后首次双击 setup.cmd 联网安装组件，以后双击 start.cmd。

计算完成后点“用 Origin 绘图并下载”，等待压缩包下载后解压，打开 WaterLab.opju。两张图使用独立工作簿中的实测值和拟合曲线。拟合由 Water Lab 计算，修改读数须回到网页重新计算下载。每次导出使用独立的 Origin 实例。不要将程序放进 Origin 安装目录。

程序自动识别本机 Codex 的 originpro Python 环境或当前环境，也可以通过 WATERLAB_ORIGIN_PYTHON 指定解释器。origin_bridge.py 内置专用 stdio MCP 服务。学校部署时请将 /api/v1/origin 保留在学生电脑端，禁止通过公共代理暴露。

Windows 在原电脑上双击 start.cmd。其他电脑建议用 Python 3.12 创建虚拟环境，在本目录运行以下命令。

    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe app.py 8786 --open

Linux 或 macOS 请把解释器路径改为 .venv/bin/python。打开 http://127.0.0.1:8786/ 使用网页，/docs 查看 API。命令行启动时用 Ctrl+C 停止。网页需要通过服务访问，不支持直接打开 HTML。

示例采用原实验的 11 组数据，换算按各行气压进行。全点回归应得斜率 −4785.889066 K、平均摩尔汽化焓 39.79 kJ/mol。默认不做仪器校正。网页修改仅在当前页面保留，刷新或载入示例会重置，请先导出 CSV。

core.py 提供独立计算函数。app.py 提供本地 HTTP 接口，report.py 生成图表与英文学习版 Word。通过浏览器打印可保存结果 PDF。示例图由程序重新绘制，无需 Origin。

学校集成时可由学校后端调用同机接口，或将 core.analyze 和报告函数接入学校现有服务。当前仅供本机试用，未配置账号、访问控制、生产并发与上传隔离。正式上线前由学校网关处理这些需求。




### 19D 气相甘氨酸的理论研究

进入实验后可载入 HF/6-31G(d) 教学示例。按 NE、TS、ZW 的顺序输入 H 和 G（Hartree），以 NE 为零点比较相对值。示例候选 TS 的 G 低于所选 ZW，尚未通过 IRC 确认连接关系，不能据此报告反应能垒。红外数据每行填写波数和强度。24 个理论峰来自 NE 的振动计算，匹配结果还需结合振动动画和样品物态判断。

### D-101 大孔树脂吸附动力学

以源码运行或重新构建离线页即可使用。原始 CSV 和四张 Origin 参考图在 resin 目录。输入读数后由浏览器重绘，支持下载 PNG、处理表 CSV 和 Word 空白模板。参考图仅对应示例。

在上表 API 前缀下 GET example 获取输入，POST analyze 提交同格式 JSON，GET template.docx 获取模板。params 依次为标准空白、样品空白、体积（mL）、C1 初浓度（g/L）、C1 质量（g）、C2 初浓度、C2 质量。standard 为浓度和原始吸光度的数对，series 为两组时间（min）和原始吸光度数对。示例的质量、体积为原计算假设。C1 的 60–100 min 五点属于外推，处理表用 extrapolated=1 标出。拟合保留所有点。非线性拟合按 q 残差平方和最小化，线性化按 t/q 残差拟合，参数应分别报告。
