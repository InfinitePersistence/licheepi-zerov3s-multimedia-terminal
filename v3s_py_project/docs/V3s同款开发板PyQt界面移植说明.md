# V3s 同款开发板 PyQt 界面移植说明

本文档用于把本工程移植到同款 V3s 开发板。工程目标是在 240x320 framebuffer 小屏上运行 PyQt5 图形界面，通过板载 LRADC 按键完成页面切换和基础媒体操作。

## 1. 目标运行环境

开发板侧需要具备以下能力：

- Linux framebuffer：`/dev/fb0`
- 输入事件设备：`/dev/input/event0`
- Python 3
- Qt5 / Qt5Base GUI / Widgets / linuxfb
- PyQt5
- Qt PNG/JPEG 图片支持
- 可用字体，或工程内置字体可被 PyQt 加载
- FFmpeg/ffplay，用于音频、图片显示
- GStreamer/ALSA 可选，用于验证音频链路
- mplayer 可选，用于视频 framebuffer 播放
- OpenCV 可选，用于相机预览、拍照、录像

本工程默认适配：

- 屏幕分辨率：240x320
- framebuffer：16bpp RGB565
- Qt 平台插件：linuxfb
- 运行目录：`/root/v3s_py_project`

## 2. Buildroot 关键配置

在 Buildroot 中建议至少打开以下能力：

```text
BR2_PACKAGE_PYTHON3=y
BR2_PACKAGE_PYTHON3_PYEXPAT=y

BR2_PACKAGE_QT5=y
BR2_PACKAGE_QT5BASE=y
BR2_PACKAGE_QT5BASE_GUI=y
BR2_PACKAGE_QT5BASE_WIDGETS=y
BR2_PACKAGE_QT5BASE_LINUXFB=y
BR2_PACKAGE_QT5BASE_PNG=y
BR2_PACKAGE_QT5BASE_JPEG=y
BR2_PACKAGE_QT5BASE_FONTCONFIG=y

BR2_PACKAGE_PYTHON_PYQT5=y
BR2_PACKAGE_DEJAVU=y

BR2_PACKAGE_FFMPEG=y
BR2_PACKAGE_GSTREAMER1=y
BR2_PACKAGE_GST1_PLUGINS_BASE=y
BR2_PACKAGE_GST1_PLUGINS_GOOD=y
```

如果继续使用旧 GCC 6 外部工具链，遇到 C++17 包编译失败时，不要急着整体换工具链。优先检查是否误选了不必要的软件包。常见需要关闭的包包括：

```text
# BR2_PACKAGE_ZXING_CPP is not set
# BR2_PACKAGE_GST1_PLUGINS_BAD_ZXING is not set
# BR2_PACKAGE_TAGLIB is not set
# BR2_PACKAGE_GST1_PLUGINS_GOOD_PLUGIN_TAGLIB is not set
# BR2_PACKAGE_MESA3D_GALLIUM_DRIVER_NOUVEAU is not set
# BR2_PACKAGE_LIBDRM_NOUVEAU is not set
```

## 3. 编译和同步根文件系统

Buildroot 目录示例：

```bash
cd /home/bohan/V3s/tools/buildroot-2025.02.4
make ARCH=arm olddefconfig
make ARCH=arm -j3
```

如果刚刚打开了 Qt 图片或字体相关选项，建议强制重编 Qt5Base：

```bash
make qt5base-dirclean
make ARCH=arm -j3
```

NFS 根文件系统路径示例：

```bash
sudo find /opt/myrootfs -mindepth 1 -maxdepth 1 -exec rm -rf {} +
sudo tar -xpf output/images/rootfs.tar -C /opt/myrootfs
sudo cp -a /home/bohan/Desktop/mySpace/V3s/v3s_py_project /opt/myrootfs/root/
sync
```

## 4. 开发板运行方式

开发板启动后执行：

```bash
cd /root/v3s_py_project
python3 main.py
```

程序中已默认设置：

```python
QT_QPA_PLATFORM=linuxfb
QT_QPA_FONTDIR=/root/v3s_py_project/fonts
```

如需手动指定，也可以这样运行：

```bash
QT_QPA_PLATFORM=linuxfb QT_QPA_FONTDIR=/root/v3s_py_project/fonts python3 main.py
```

## 5. 目录说明

```text
v3s_py_project/
├── main.py                 程序入口，加载字体并创建主窗口
├── PageManager.py          页面栈管理和按键分发
├── key_scan.py             读取 /dev/input/event0 的 LRADC 按键
├── app_ui.py               通用页面布局、按钮和高亮逻辑
├── ui_assets.py            图片、图标、字体样式辅助函数
├── MyMain_page.py          主菜单页面
├── Music_page.py           音乐页面
├── Video_page.py           视频页面
├── picture_page.py         图片页面
├── Cmera_page.py           相机页面
├── picture/                背景图和图标
├── fonts/                  工程随带字体
├── music/                  放音频文件
├── video/                  放视频文件
└── images/                 放图片文件，也是相机照片保存目录
```

## 6. 按键映射

默认读取 `/dev/input/event0`，映射在 `key_scan.py`：

```python
115: "home"
114: "next"
0x161: "prev"
0x160: "enter"
```

如果其他开发板按键码不同，先在板子上运行：

```bash
hexdump /dev/input/event0
```

或使用 `evtest` 观察按键 code，然后修改 `key_scan.py` 的 `key_map`。

在 PC 或虚拟机上调试时，可以用键盘模拟：

```text
方向键/上下左右：prev/next
Enter：enter
Esc/Backspace/Home：home
```

## 7. 功能验证命令

检查 Python：

```bash
python3 --version
python3 -c "import xml; print('xml OK')"
python3 -c "from PyQt5 import QtCore; print(QtCore.QT_VERSION_STR)"
```

检查 Qt 图片格式：

```bash
python3 - <<'EOF'
from PyQt5.QtGui import QImageReader
print([bytes(x).decode() for x in QImageReader.supportedImageFormats()])
EOF
```

输出中应包含：

```text
png
jpg
jpeg
```

检查 linuxfb 插件：

```bash
find /usr/lib -name "libqlinuxfb.so"
ldd /usr/lib/qt/plugins/platforms/libqlinuxfb.so
```

检查 framebuffer：

```bash
cat /sys/class/graphics/fb0/name
cat /sys/class/graphics/fb0/virtual_size
cat /sys/class/graphics/fb0/bits_per_pixel
```

检查音频链路：

```bash
aplay -l
ffmpeg -f lavfi -i sine=frequency=440:duration=3 -ar 48000 -ac 2 /tmp/test.wav
aplay /tmp/test.wav
gst-launch-1.0 audiotestsrc ! audioconvert ! audioresample ! alsasink
```

## 8. 常见问题

### Qt 提示 Cannot find font directory

优先打开 Buildroot 的字体和 fontconfig 支持：

```text
BR2_PACKAGE_QT5BASE_FONTCONFIG=y
BR2_PACKAGE_DEJAVU=y
```

本工程也随带 `fonts/DejaVuSans.ttf`，程序启动时会自动加载，能减少目标板字体缺失造成的显示异常。

### Could not create pixmap from xxx.png

通常是 Qt5Base 没有启用 PNG 支持。打开：

```text
BR2_PACKAGE_QT5BASE_PNG=y
BR2_PACKAGE_QT5BASE_JPEG=y
```

然后执行：

```bash
make qt5base-dirclean
make ARCH=arm -j3
```

### python3 找不到 xml

PyQt5 的 `uic` 或部分模块依赖 Python XML 支持。打开：

```text
BR2_PACKAGE_PYTHON3_PYEXPAT=y
```

### 只有命令行，没有界面显示

检查：

```bash
echo $QT_QPA_PLATFORM
find /usr/lib -name "libqlinuxfb.so"
ls -l /dev/fb0
```

必要时用：

```bash
QT_QPA_PLATFORM=linuxfb python3 main.py
```

### 相机页面显示 OpenCV missing

说明根文件系统中没有 OpenCV Python 模块。可以先不启用相机功能，或者在 Buildroot 中移植 OpenCV 和 Python 绑定。

## 9. 工程维护建议

- 不要把 `.ui` 文件运行时加载作为目标板依赖，目标板上尽量直接运行 `.py` 页面代码。
- 图片资源可以直接放在 `picture/`，无需依赖 `pyrcc5`。
- 小屏界面优先使用固定尺寸、少文字、明显焦点态。
- 每次新增 Buildroot 包后，先在板子上用最小命令验证库本身，再接入 PyQt 界面。
- 保留外部工具链时，尽量避免选中需要较新 C++ 标准库的软件包。
