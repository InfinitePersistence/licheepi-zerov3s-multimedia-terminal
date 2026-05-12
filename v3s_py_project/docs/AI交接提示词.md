# AI 交接提示词

把下面这段提示词发给新的 AI 助手，可以快速说明当前工程、板子环境和协作要求。

```text
你正在接手一个 Allwinner V3s 开发板 PyQt5 小屏 UI 工程。请先阅读工程目录，不要先大改。

工程路径：
- PC/虚拟机侧：/home/bohan/Desktop/mySpace/V3s/v3s_py_project
- Windows 映射路径：Z:\Desktop\mySpace\V3s\v3s_py_project
- 目标板运行路径：/root/v3s_py_project
- Buildroot 路径：/home/bohan/V3s/tools/buildroot-2025.02.4
- NFS 根文件系统：/opt/myrootfs

开发板环境：
- Allwinner V3s
- framebuffer：/dev/fb0
- 屏幕：240x320
- fb 名称：ili9341drmfb
- bpp：16
- 输入：/dev/input/event0，LRADC 按键
- Qt 平台：linuxfb
- 程序入口：main.py

Buildroot 已移植能力：
- Python 3.12
- Qt5 / Qt5Base GUI / Widgets / linuxfb
- PyQt5
- Python xml/pyexpat
- Qt PNG/JPEG 图片支持
- DejaVu 字体/fontconfig
- FFmpeg
- GStreamer
- ALSA

当前工程结构：
- main.py：程序入口，设置 QT_QPA_PLATFORM=linuxfb，加载 fonts/DejaVuSans.ttf
- PageManager.py：QStackedWidget 页面栈管理和按键分发
- key_scan.py：读取 /dev/input/event0，并映射 prev/next/enter/home
- app_ui.py：通用页面布局、按钮、焦点高亮
- ui_assets.py：资源路径、图标、样式
- MyMain_page.py：主页
- Music_page.py：音乐播放页，调用 ffplay
- Video_page.py：视频播放页，调用 mplayer fbdev2
- picture_page.py：图片页，调用 ffmpeg 输出 fbdev
- Cmera_page.py：相机页，依赖 cv2，可选
- picture/：背景图和图标
- fonts/：随工程携带字体

协作要求：
- 使用中文回答。
- 先读代码再改，不要凭空重构。
- 保持 240x320 小屏可读性，不要做大屏网页风格。
- 优先保留 linuxfb、按键操作和单窗口页面栈结构。
- 不要重新引入 pyrcc5/resource_rc.py 作为硬依赖。
- 图片资源直接从 picture/ 加载。
- 修改后运行 python -m py_compile 检查所有 .py。
- 如果涉及 Buildroot，保留当前外部工具链，不要整份覆盖 .config。
- 如果要同步到开发板，使用：
  sudo rm -rf /opt/myrootfs/root/v3s_py_project
  sudo cp -a /home/bohan/Desktop/mySpace/V3s/v3s_py_project /opt/myrootfs/root/
  sync

常用开发板运行命令：
cd /root/v3s_py_project
QT_QPA_PLATFORM=linuxfb QT_QPA_FONTDIR=/root/v3s_py_project/fonts python3 main.py

如果界面图片加载失败，先检查 Qt 是否支持 png：
python3 - <<'EOF'
from PyQt5.QtGui import QImageReader
print([bytes(x).decode() for x in QImageReader.supportedImageFormats()])
EOF

如果没有 png/jpg，需要在 Buildroot 中打开：
BR2_PACKAGE_QT5BASE_PNG=y
BR2_PACKAGE_QT5BASE_JPEG=y
然后 make qt5base-dirclean && make ARCH=arm -j3。
```
