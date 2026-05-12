# PyQt 界面移植与底层接口调试

本文记录在嵌入式 Linux 上移植 PyQt 界面时，如何验证 framebuffer、输入按键、音频、摄像头、图片和视频播放等底层接口。

示例环境是 V3s / Lichee Pi Zero / Buildroot / Qt linuxfb / PyQt5。换到其他板子时，流程仍然适用，只需要替换设备节点、分辨率、像素格式和资源路径。

## 整体思路

PyQt 在嵌入式板子上只是应用层。真正决定能不能显示、播放、拍照的是下面这些接口：

```text
PyQt 应用
  |
  |-- Qt 平台插件：linuxfb
  |     `-- /dev/fb0
  |
  |-- 输入按键
  |     `-- /dev/input/eventX
  |
  |-- 音频播放
  |     `-- ALSA / ffplay / aplay / speaker-test
  |
  |-- 摄像头
  |     `-- /dev/video0 / V4L2 / fswebcam / v4l2-ctl
  |
  |-- 图片和视频显示
        `-- ffmpeg / mplayer / framebuffer
```

调试顺序应该从底层到应用层：

1. 先用命令行验证 `/dev/fb0`、`/dev/input/eventX`、`/dev/video0`、ALSA。
2. 再用最小 Python / PyQt 程序验证 Qt 能否显示。
3. 最后把已经验证过的命令封装进 PyQt 页面。

嵌入式界面问题经常是设备节点、像素格式、mixer 静音、字体、Qt 平台插件、CMA 连续内存不足导致的。

## Buildroot 依赖

### Python 与 Qt

PyQt5 运行需要：

```text
BR2_PACKAGE_PYTHON3=y
BR2_PACKAGE_QT5=y
BR2_PACKAGE_QT5BASE=y
BR2_PACKAGE_QT5BASE_GUI=y
BR2_PACKAGE_QT5BASE_WIDGETS=y
BR2_PACKAGE_QT5BASE_LINUXFB=y
BR2_PACKAGE_PYTHON_PYQT5=y
```

常用图像和字体依赖：

```text
BR2_PACKAGE_QT5BASE_PNG=y
BR2_PACKAGE_QT5BASE_JPEG=y
BR2_PACKAGE_FREETYPE=y
BR2_PACKAGE_FONTCONFIG=y
```

如果 Qt5Base 配置时报：

```text
ERROR: Feature 'system-pcre2' was enabled, but the pre-condition 'libs.pcre2' failed.
```

需要启用 pcre2：

```text
BR2_PACKAGE_PCRE2=y
BR2_PACKAGE_PCRE2_16=y
```

### 多媒体工具

音频、视频、图片和摄像头调试建议保留这些工具：

```text
BR2_PACKAGE_ALSA_UTILS=y
BR2_PACKAGE_FFMPEG=y
BR2_PACKAGE_FFMPEG_FFMPEG=y
BR2_PACKAGE_FFMPEG_FFPLAY=y
BR2_PACKAGE_MPLAYER=y
BR2_PACKAGE_FSWEBCAM=y
BR2_PACKAGE_V4L_UTILS=y
```

各工具用途：

| 工具 | 用途 |
| --- | --- |
| `aplay` | 播放 wav，验证 ALSA 输出 |
| `speaker-test` | 生成测试音，验证声卡和 mixer |
| `amixer` | 查询和打开音量、解除静音 |
| `ffplay` | 无界面播放音频 |
| `ffmpeg` | 转码、缩放、像素格式转换 |
| `mplayer` | 通过 fbdev 播放视频 |
| `v4l2-ctl` | 查看摄像头格式、分辨率、控制项 |
| `media-ctl` | 查看 media pipeline |
| `fswebcam` | 从 `/dev/video0` 抓图，适合验证摄像头 |

查询配置是否打开：

```sh
cd ~/V3s/tools/buildroot-2025.02.4
grep -E 'BR2_PACKAGE_PYTHON3|BR2_PACKAGE_QT5|BR2_PACKAGE_QT5BASE|BR2_PACKAGE_PYTHON_PYQT5|BR2_PACKAGE_FFMPEG|BR2_PACKAGE_FSWEBCAM|BR2_PACKAGE_V4L_UTILS|BR2_PACKAGE_ALSA_UTILS|BR2_PACKAGE_MPLAYER' .config
```

## Qt linuxfb

没有 X11、Wayland 的小屏项目通常使用 Qt linuxfb：

```sh
export QT_QPA_PLATFORM=linuxfb
python3 main.py
```

也可以在程序入口里设置：

```python
os.environ.setdefault("QT_QPA_PLATFORM", "linuxfb")
```

linuxfb 直接使用 framebuffer：

```text
/dev/fb0
```

验证 Qt linuxfb 插件是否存在：

```sh
find /usr/lib -name "libqlinuxfb.so"
ldd /usr/lib/qt/plugins/platforms/libqlinuxfb.so
```

验证 PyQt：

```sh
python3 --version
python3 -c "from PyQt5.QtCore import QT_VERSION_STR, PYQT_VERSION_STR; print(QT_VERSION_STR, PYQT_VERSION_STR)"
python3 -c "from PyQt5.QtWidgets import QApplication; print('PyQt5 widgets OK')"
```

如果出现字体警告：

```text
QFontDatabase: Cannot find font directory /usr/lib/fonts.
```

说明 Qt 可以运行，但系统没有可用字体。处理方法：

1. 在根文件系统里放字体，例如 `/usr/lib/fonts` 或应用目录 `fonts`。
2. 设置 `QT_QPA_FONTDIR`。
3. 在程序中用 `QFontDatabase.addApplicationFont()` 加载字体。

## framebuffer 验证

先查 framebuffer 信息：

```sh
ls -l /dev/fb0
cat /sys/class/graphics/fb0/name
cat /sys/class/graphics/fb0/virtual_size
cat /sys/class/graphics/fb0/bits_per_pixel
cat /sys/class/graphics/fb0/stride 2>/dev/null
```

本项目屏幕信息：

```text
name: ili9341drmfb
virtual_size: 240,320
bits_per_pixel: 16
```

16bpp 一般使用 RGB565。图片写入 framebuffer 时，需要转换成 `rgb565le`：

```sh
ffmpeg -y -i test.jpg -vf "scale=240:320,format=rgb565le" -f rawvideo /tmp/fb.raw
cat /tmp/fb.raw > /dev/fb0
```

注意：`cat raw > /dev/fb0` 会绕过 Qt 直接刷屏。它适合命令行验证，不适合在 Qt 程序运行时长期使用，否则会覆盖 Qt 界面。

Qt 程序内部显示图片时，更推荐：

```text
JPEG/PNG -> QPixmap -> QLabel
```

也就是让 Qt 通过 linuxfb 统一刷新屏幕，不要让多个程序同时写 `/dev/fb0`。

## 输入按键

查看输入设备：

```sh
ls /dev/input
cat /proc/bus/input/devices
```

本项目的按键设备：

```text
/dev/input/event0
Name="1c22800.lradc"
Handlers=kbd event0
```

如果系统有 `evtest`，可以直接看按键码：

```sh
evtest /dev/input/event0
```

没有 `evtest` 时，可以在 Python 中读取 Linux input event。32 位 ARM 上常见结构是：

```python
event_format = "llHHI"
```

字段含义：

```text
long tv_sec
long tv_usec
unsigned short type
unsigned short code
unsigned int value
```

只处理按下事件：

```python
if evtype == 0x01 and value == 1:
    handle_key(code)
```

`type == 0x01` 表示 `EV_KEY`。`value == 1` 表示按下，`value == 0` 表示释放，`value == 2` 表示长按重复。

应用里不要阻塞读取 `/dev/input/event0`，否则界面会卡住。推荐做法：

1. 用 `os.O_NONBLOCK` 打开事件设备。
2. 用 `select.select()` 检查是否可读。
3. 用 `QTimer` 周期读取。
4. 把底层按键码转换成逻辑键，例如 `prev`、`next`、`enter`、`home`。

## 音频播放

### 验证 ALSA

查看声卡：

```sh
aplay -l
cat /proc/asound/cards
```

板子默认静音时，先查看 mixer 控件：

```sh
amixer scontrols
amixer controls
```

常见解除静音命令：

```sh
amixer set 'Headphone' 100% unmute
amixer set 'DAC' 100% unmute
amixer set 'AIF1 Slot 0 Digital DAC' 100% unmute
```

不同内核和声卡驱动的 mixer 名字可能不同。不要死记控件名，应该先用 `amixer scontrols` 查当前系统实际名字。

生成测试音：

```sh
speaker-test -D default -c 2 -t sine -f 440
```

生成 wav 并播放：

```sh
ffmpeg -f lavfi -i sine=frequency=440:duration=3 -ar 48000 -ac 2 /tmp/test.wav
aplay /tmp/test.wav
```

### PyQt 中播放音乐

本项目音乐文件目录：

```text
/root/v3s_py_project/music
```

NFS 主机对应目录：

```text
/opt/myrootfs/root/v3s_py_project/music
```

支持后缀：

```text
.mp3 .wav .ogg .flac
```

播放命令：

```sh
ffplay -nodisp -autoexit music_file
```

在 PyQt 中用 `subprocess.Popen()` 启动播放器，页面退出时必须终止进程，避免后台继续占用声卡。

## 摄像头与像素格式

### 查询摄像头

查看设备：

```sh
ls -l /dev/video*
dmesg | grep -Ei "csi|camera|video|ov|sensor"
v4l2-ctl --list-devices
v4l2-ctl -d /dev/video0 --all
v4l2-ctl -d /dev/video0 --list-formats-ext
```

本项目 OV2640 已识别：

```text
ov2640 Product ID 26:42 Manufacturer ID 7f:a2
/dev/video0
```

常见格式名之间的对应关系：

| 场景 | 格式名 |
| --- | --- |
| V4L2 fourcc | `UYVY` |
| fswebcam | `-p UYVY` |
| ffmpeg rawvideo | `-pix_fmt uyvy422` |
| ffmpeg v4l2 input | `-input_format uyvy422` |

格式名不同不代表格式不同。调试时必须确认工具需要的是 fourcc 名称还是 ffmpeg pixel format 名称。

### 稳定抓图路径

本项目实测稳定抓图命令：

```sh
fswebcam -S 20 -d /dev/video0 -p UYVY -r 800x600 --no-banner /root/tmp.jpg
```

含义：

| 参数 | 作用 |
| --- | --- |
| `-S 20` | 跳过前 20 帧，让曝光和白平衡稳定 |
| `-d /dev/video0` | 指定摄像头设备 |
| `-p UYVY` | 指定 V4L2 采集格式 |
| `-r 800x600` | 指定分辨率 |
| `--no-banner` | 不在图片底部添加文字 |

如果需要保存原始帧：

```sh
fswebcam -S 20 -d /dev/video0 -p UYVY -r 800x600 --no-banner --dumpframe /root/dump.uyvy /root/tmp.jpg
```

把 UYVY 原始帧转换成屏幕可显示的 RGB565：

```sh
ffmpeg -y -f rawvideo -pix_fmt uyvy422 -s 800x600 -i /root/dump.uyvy -vf "scale=240:320,format=rgb565le" -f rawvideo /root/fb.raw
cat /root/fb.raw > /dev/fb0
```

这条命令适合验证摄像头采集、格式转换和屏幕显示三件事。验证通过后，在 PyQt 程序里不要继续 `cat /dev/fb0`，而是让 `fswebcam` 生成 jpg，再用 `QPixmap` 显示。

### 为什么不用 ffmpeg 直接打开摄像头

`ffmpeg -f v4l2 -i /dev/video0` 理论上也能抓图，但在资源紧张的板子上可能出现：

```text
cma_alloc failed
dma_alloc_coherent failed
Broken pipe
flower/noisy image
```

原因可能是：

1. V4L2 输出格式和 sensor media bus 格式没有完全匹配。
2. ffmpeg 直接打开摄像头时申请 DMA buffer 更激进。
3. 64MiB RAM 的小系统 CMA 只有 16MiB，连续内存容易不足。
4. 预览程序反复启动采集进程，会放大内存碎片和驱动压力。

经验：

1. 先用 `fswebcam` 找到一条稳定抓图命令。
2. 再把这条命令封装到 PyQt 里。
3. 不要在应用里自动轮换多个摄像头格式。
4. 预览刷新间隔不要太短，小板子可以 2 到 3 秒抓一帧。
5. 拍照保存当前稳定预览帧，避免同时开两个采集进程。

如果确实需要连续视频预览，应考虑：

1. 增大 CMA，例如启动参数 `cma=32M`。
2. 降低分辨率。
3. 使用 mmap/V4L2 自己管理 buffer。
4. 使用 GStreamer 或专门的视频显示通道。

## 图片显示

图片文件目录：

```text
/root/v3s_py_project/images
```

支持后缀：

```text
.jpg .jpeg .png .bmp
```

如果只是 PyQt 页面内显示图片，用 `QPixmap` 最稳定：

```python
pixmap = QPixmap(path)
label.setPixmap(pixmap.scaled(label.size(), Qt.KeepAspectRatio))
```

如果要脱离 Qt 直接显示到屏幕，可以用：

```sh
ffmpeg -y -i picture.jpg -vf "scale=240:320,format=rgb565le" -f rawvideo /tmp/fb.raw
cat /tmp/fb.raw > /dev/fb0
```

直接写 `/dev/fb0` 的方法会覆盖 Qt 界面，因此只能作为调试命令或独占显示方式。

## 视频播放

视频文件目录：

```text
/root/v3s_py_project/video
```

支持后缀：

```text
.mp4 .avi .mkv .mov
```

本项目用 mplayer 通过 framebuffer 播放：

```sh
mplayer -vo fbdev2 -vf scale=240:320 video_file
```

调试视频时先在命令行单独跑：

```sh
mplayer -vo fbdev2 -vf scale=240:320 /root/v3s_py_project/video/test.mp4
```

如果视频能播放但 Qt 界面被覆盖，这是正常现象，因为 mplayer 也在直接写 framebuffer。页面退出时必须终止 mplayer 进程，让 Qt 重绘界面。

## NFS 部署

NFS 根文件系统示例：

```text
/opt/myrootfs
```

PyQt 工程在板子上的路径：

```text
/root/v3s_py_project
```

Ubuntu 主机对应路径：

```text
/opt/myrootfs/root/v3s_py_project
```

同步工程：

```sh
sudo rsync -a /home/bohan/Desktop/mySpace/V3s/v3s_py_project/ /opt/myrootfs/root/v3s_py_project/
sync
```

板子运行：

```sh
cd /root/v3s_py_project
python3 main.py
```

运行前清理旧进程：

```sh
pkill ffmpeg 2>/dev/null
pkill fswebcam 2>/dev/null
pkill mplayer 2>/dev/null
pkill ffplay 2>/dev/null
```

## 常见问题

### PyQt5 可以 import，但 uic 报 xml 不存在

现象：

```text
ModuleNotFoundError: No module named 'xml'
```

处理：

```text
启用 Python 标准库 XML 相关选项，或者避免在板子上运行时动态 loadUi。
```

嵌入式项目更推荐在开发机生成 Python 界面代码，或者直接手写轻量级 QWidget 代码，减少运行时依赖。

### Qt 没有画面

检查：

```sh
echo $QT_QPA_PLATFORM
find /usr/lib -name "libqlinuxfb.so"
cat /sys/class/graphics/fb0/virtual_size
cat /sys/class/graphics/fb0/bits_per_pixel
```

处理：

```sh
export QT_QPA_PLATFORM=linuxfb
```

如果 framebuffer 是 16bpp，调试 raw 显示时必须使用 `rgb565le`。

### 摄像头花屏

按顺序排查：

```sh
v4l2-ctl -d /dev/video0 --all
v4l2-ctl -d /dev/video0 --list-formats-ext
fswebcam -S 20 -d /dev/video0 -p UYVY -r 800x600 --no-banner /root/test.jpg
```

如果 `fswebcam` 正常，说明摄像头驱动、设备树、CSI 基本可用。应用层应优先复用这条稳定命令。

如果所有方式都花屏，再检查：

1. 设备树的 `pclk-sample`。
2. `hsync-active` 和 `vsync-active`。
3. `bus-width` 和 `data-shift`。
4. sensor 输出格式和 CSI 输入格式。
5. CMA 是否不足。

### 摄像头 DMA 分配失败

现象：

```text
cma_alloc failed
dma_alloc_coherent failed
```

检查：

```sh
cat /proc/cmdline
dmesg | grep -i cma
cat /proc/meminfo | grep -i cma
```

处理思路：

1. 降低采集分辨率。
2. 降低预览刷新率。
3. 避免多个程序同时打开 `/dev/video0`。
4. 增大 CMA，例如启动参数添加 `cma=32M`。

### 板子上电默认静音

检查：

```sh
amixer scontrols
amixer controls
aplay -l
```

手动打开后再播放：

```sh
speaker-test -D default -c 2 -t sine -f 440
```

确认可用后，把对应 `amixer set ...` 命令放进启动脚本。

## 可复用经验

1. 每个外设先用命令行验证，不要直接写进 UI。
2. 命令行验证必须记录完整参数，包括设备节点、分辨率、像素格式、采样率。
3. PyQt 程序只封装已经验证稳定的命令。
4. framebuffer、摄像头、声卡都属于独占或半独占资源，页面退出时必须释放进程。
5. 小内存板子不要高频创建视频采集进程。
6. 摄像头像素格式要区分 V4L2 fourcc、ffmpeg pix_fmt、fswebcam 参数名。
7. 16bpp framebuffer 通常需要 `rgb565le`。
8. Qt linuxfb 不需要桌面环境，但必须有 `libqlinuxfb.so`。
9. 字体缺失不一定导致程序不能运行，但会导致界面文字异常或警告。
10. NFS 开发时改完主机文件后执行 `sync`，板子上重新运行程序即可。

## 项目目录建议

一个简单的嵌入式 PyQt 工程可以按下面组织：

```text
v3s_py_project/
  main.py
  PageManager.py
  key_scan.py
  MyMain_page.py
  Music_page.py
  Video_page.py
  Cmera_page.py
  picture_page.py
  picture/
  fonts/
  music/
  video/
  images/
```

目录用途：

| 目录 | 用途 |
| --- | --- |
| `picture/` | 图标、背景图等 UI 资源 |
| `fonts/` | 应用自带字体 |
| `music/` | 音频测试文件 |
| `video/` | 视频测试文件 |
| `images/` | 摄像头照片和图片浏览 |

资源文件和媒体文件分开存放，方便以后换界面素材或替换测试数据。

