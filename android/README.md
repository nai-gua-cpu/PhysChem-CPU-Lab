# PhysChem CPU Lab 安卓版

Android 8.0 及以上，使用系统 WebView。无需网络。点击目录选择实验，数据页可粘贴两列或三列读数，也可导入按模板填写的 UTF-8 CSV。离开应用前请导出数据。Word 模板在报告与模板页。可编辑 Origin 工程与自动填写的 Word 草稿由 Windows 版生成。

## 构建

在仓库根目录安装 requirements.txt 所列环境。使用 Python 3.11 或更新版，运行 python android/assets.py build/assets。使用 JDK 17、Android SDK Platform 34 和 Build Tools 34。将 logo.png 放入 build/res/drawable-nodpi，然后执行以下步骤，最后使用自己的签名密钥。

```sh
mkdir -p build/classes build/dex
aapt2 compile --dir build/res -o build/res.zip
aapt2 link -o build/base.apk --manifest android/AndroidManifest.xml -I "$ANDROID_JAR" -A build/assets build/res.zip
javac -encoding UTF-8 -source 8 -target 8 -classpath "$ANDROID_JAR" -d build/classes android/Main.java
jar cf build/main.jar -C build/classes .
d8 --min-api 26 --lib "$ANDROID_JAR" --output build/dex build/main.jar
jar uf build/base.apk -C build/dex classes.dex
zipalign -f 4 build/base.apk build/aligned.apk
apksigner sign --ks "$KEYSTORE" --out build/PhysChem.apk build/aligned.apk
apksigner verify --verbose build/PhysChem.apk
```

ANDROID_JAR 指向 SDK 中的 android.jar。KEYSTORE 指向本地签名文件，签名文件和密码不入库。
