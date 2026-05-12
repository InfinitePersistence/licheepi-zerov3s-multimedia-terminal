# Lichee Zero V3s Multimedia Terminal

这是一个基于 Lichee Pi Zero / Allwinner V3s 的嵌入式 Linux 多媒体终端工程。项目重点不在桌面应用本身，而在 V3s 平台从启动链路、内核裁剪、设备树适配、Buildroot 根文件系统到外设验证的完整移植过程。

应用层使用 PyQt 只是最终的人机界面实现；真正的工程核心是让板子能够稳定启动、驱动 SPI 屏、摄像头、音频、网络和多媒体工具链，并形成可复现的交付文件。

## 硬件与系统

目标硬件：

```text
Board: Lichee Pi Zero / Allwinner V3s
CPU: ARM Cortex-A7
RAM: 64 MiB
Display: ILI9341 SPI LCD, 240x320, RGB565
Camera: OV2640 via CSI
Audio: V3s internal codec / ALSA
Boot media: SD card
Rootfs: Buildroot
```

软件组件：

```text
U-Boot: 2017.01-rc2
Linux kernel: 5.4.31
Buildroot: 2025.02.4
Toolchain: external Linaro arm-linux-gnueabihf gcc 6.3.1
UI runtime: Python3 + Qt5 linuxfb + PyQt5
```

## 仓库内容

```text
buildroot/
  buildroot.config
    Buildroot 最终配置备份，用于复现 rootfs。

kernel/
  kernel.config
    Linux kernel 最终配置备份。

  sun8i-v3s-licheepi-zero.dts
    当前工程使用的设备树源码。

  sun8i-v3s-licheepi-zero.dtb
    已编译好的设备树 blob，可直接放入 boot 分区或 TFTP 目录。

  uImage
    已编译好的内核镜像。

uboot/
  uboot_env.txt
    SD 卡启动使用的 U-Boot bootargs / bootcmd 记录。

v3s_py_project/
  应用层工程。负责多媒体终端界面、按键扫描、音乐/图片/视频/摄像头页面。

notes/
  移植和调试笔记。

ui/
  UI 修改计划和任务记录。
```

仓库没有包含完整 Linux / U-Boot / Buildroot 源码树，也没有包含大体积音乐、视频素材和 SD 卡整卡镜像。这样做是为了让仓库保持可读、可维护，并避免把第三方源码和大媒体文件直接塞进 Git。

## 启动链路

SD 卡启动链路：

```text
BootROM
  -> U-Boot SPL
  -> U-Boot
  -> FAT boot partition
       |-- uImage
       `-- sun8i-v3s-licheepi-zero.dtb
  -> ext4 rootfs partition
  -> /etc/init.d/S99v3s-ui
  -> /root/v3s_py_project/main.py
```

当前 U-Boot 环境记录在：

```text
uboot/uboot_env.txt
```

典型 SD 启动参数：

```text
bootargs=console=tty0 console=ttyS0,115200 root=/dev/mmcblk0p2 rootwait rw loglevel=1 vt.global_cursor_default=0 fbcon=logo-count:1
bootcmd=fatload mmc 0:1 0x41000000 uImage; fatload mmc 0:1 0x41C00000 sun8i-v3s-licheepi-zero.dtb; bootm 0x41000000 - 0x41C00000
```

在 U-Boot 中写入：

```bash
setenv bootargs 'console=tty0 console=ttyS0,115200 root=/dev/mmcblk0p2 rootwait rw loglevel=1 vt.global_cursor_default=0 fbcon=logo-count:1'
setenv bootcmd 'fatload mmc 0:1 0x41000000 uImage; fatload mmc 0:1 0x41C00000 sun8i-v3s-licheepi-zero.dtb; bootm 0x41000000 - 0x41C00000'
saveenv
```

## 内核与显示框架

当前 ILI9341 小屏采用的是 DRM tiny 框架，而不是传统 fbtft framebuffer 驱动。

关键配置：

```text
CONFIG_DRM=y
CONFIG_DRM_MIPI_DBI=y
CONFIG_DRM_FBDEV_EMULATION=y
CONFIG_TINYDRM_ILI9341=y
CONFIG_FRAMEBUFFER_CONSOLE=y
CONFIG_LOGO=y
```

设备树中屏幕节点：

```dts
&spi0 {
    pinctrl-names = "default";
    pinctrl-0 = <&spi0_pins>;
    status = "okay";

    ili9341@0 {
        compatible = "adafruit,yx240qv29";
        reg = <0>;
        spi-max-frequency = <8000000>;

        spi-cpol;
        spi-cpha;
        bgr;

        dc-gpios = <&pio 4 16 GPIO_ACTIVE_HIGH>;
        reset-gpios = <&pio 4 17 GPIO_ACTIVE_HIGH>;

        rotation = <0>;
        fps = <30>;
        buswidth = <8>;
        status = "okay";
    };
};
```

显示链路：

```text
用户态
  -> /dev/fb0
  -> DRM fbdev emulation
  -> DRM tiny ili9341
  -> MIPI DBI over SPI
  -> ILI9341 LCD
```

`/dev/fb0` 的存在不代表底层是传统 fb 驱动。本工程中 `/dev/fb0` 来自 DRM 的 fbdev 兼容层。

## SPI 屏幕频率

当前设备树中 SPI 屏幕频率设置为：

```dts
spi-max-frequency = <8000000>;
```

调试过程里测试过 3MHz、8MHz、12MHz：

```text
3MHz: 稳定，但全屏刷新能力弱。
8MHz: 当前折中值，普通 UI 和演示播放相对可用。
12MHz: 容易出现 SPI timeout，不适合作为稳定配置。
```

典型错误：

```text
spi_master spi0: spi0.0: timeout transferring ... bytes@...Hz
ili9341 spi0.0: SPI transfer failed: -110
```

如果出现连续 SPI timeout，优先回退 `spi-max-frequency`，不要先怀疑应用层。

## Buildroot 根文件系统

Buildroot 最终配置备份：

```text
buildroot/buildroot.config
```

恢复配置示例：

```bash
cd /home/bohan/V3s/tools/buildroot-2025.02.4
cp /path/to/repo/buildroot/buildroot.config .config
make ARCH=arm olddefconfig
make ARCH=arm
```

本工程保留外部 Linaro 工具链，不切换 Buildroot 内部工具链。

重点组件包括：

```text
Python3
Qt5 / Qt5Base / linuxfb
PyQt5
ALSA utils
FFmpeg
GStreamer
v4l-utils
fswebcam
BlueZ / DBus
```

实际包选择以 `buildroot/buildroot.config` 为准。

## 内核构建与部署

恢复内核配置：

```bash
cd /home/bohan/V3s/kernel/linux-5.4.31
cp /path/to/repo/kernel/kernel.config .config
make ARCH=arm olddefconfig
```

重新编译内核和设备树：

```bash
make ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- uImage
make ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- sun8i-v3s-licheepi-zero.dtb
```

部署到 SD boot 分区：

```bash
sudo mount /dev/sdb1 /mnt/v3s_boot
sudo cp arch/arm/boot/uImage /mnt/v3s_boot/uImage
sudo cp arch/arm/boot/dts/sun8i-v3s-licheepi-zero.dtb /mnt/v3s_boot/sun8i-v3s-licheepi-zero.dtb
sync
sudo umount /mnt/v3s_boot
```

部署到 TFTP 目录：

```bash
sudo cp arch/arm/boot/uImage /tftpboot/uImage
sudo cp arch/arm/boot/dts/sun8i-v3s-licheepi-zero.dtb /tftpboot/sun8i-v3s-licheepi-zero.dtb
sync
```

## 设备树调试重点

本工程主要设备树关注点：

```text
SPI0: ILI9341 LCD
I2C0: OV2640 camera sensor
CSI: sun6i-csi capture device
LRADC: board key input
Audio codec: V3s internal codec
Ethernet: NFS/TFTP/debug
```

验证屏幕：

```sh
cat /proc/fb
cat /sys/class/graphics/fb0/name
cat /sys/class/graphics/fb0/virtual_size
cat /sys/class/graphics/fb0/bits_per_pixel
```

期望类似：

```text
0 ili9341drmfb
240,320
16
```

验证摄像头：

```sh
ls -l /dev/video*
v4l2-ctl --list-devices
v4l2-ctl -d /dev/video0 --all
v4l2-ctl -d /dev/video0 --list-formats-ext
```

验证音频：

```sh
aplay -l
amixer scontrols
amixer set 'Headphone' 80% unmute
speaker-test -D default -c 2 -t sine -f 440
```

## 应用层说明

应用工程位于：

```text
v3s_py_project/
```

部署到目标 rootfs：

```bash
sudo mkdir -p /media/bohan/V3S_ROOTFS/root/v3s_py_project
sudo cp -a v3s_py_project/. /media/bohan/V3S_ROOTFS/root/v3s_py_project/
sudo cp v3s_py_project/scripts/S99v3s-ui /media/bohan/V3S_ROOTFS/etc/init.d/S99v3s-ui
sudo chmod 755 /media/bohan/V3S_ROOTFS/etc/init.d/S99v3s-ui
sync
```

板子上手动启动：

```sh
/etc/init.d/S99v3s-ui start
```

查看日志：

```sh
cat /tmp/v3s-ui.log
```

应用层使用 Qt linuxfb：

```text
QT_QPA_PLATFORM=linuxfb:fb=/dev/fb0
```

视频播放通过 `ffmpeg -f fbdev /dev/fb0` 输出到 framebuffer。由于 V3s 内存只有 64 MiB，不建议直接播放高分辨率原始 MP4，应在 PC 端预转码为低分辨率、低帧率、低复杂度格式。

## 常见问题

### SD 启动后没有进入 UI

检查应用工程是否存在：

```sh
ls -l /root/v3s_py_project/main.py
ls -l /etc/init.d/S99v3s-ui
```

手动启动并看日志：

```sh
/etc/init.d/S99v3s-ui start
cat /tmp/v3s-ui.log
```

### 串口一直刷 SPI timeout

临时降低 console 输出：

```sh
dmesg -n 1
```

根因通常是 SPI 频率过高、屏幕通信不稳定、或者应用持续全屏刷新。

### 播放视频 OOM

典型日志：

```text
Out of memory: Killed process ... ffmpeg
```

原因通常是：

```text
64 MiB RAM
PyQt 常驻
ffmpeg 软件解码
NFS/SD rootfs IO
原始视频分辨率和码率过高
```

解决方向：

```text
PC 端预转码
降低分辨率到 240x320
降低帧率到 8~12fps
优先无音频演示
避免直接播放高码率 MP4
```

## 复现建议

推荐复现顺序：

```text
1. 准备交叉工具链
2. 恢复 Buildroot 配置并构建 rootfs
3. 恢复 kernel.config 和设备树
4. 编译 uImage / dtb
5. 写入 SD 卡 boot 分区和 rootfs 分区
6. 写入 U-Boot 环境变量
7. 逐项验证 framebuffer、按键、音频、摄像头、视频
8. 最后启动应用层 UI
```

不要一开始就调 UI。嵌入式图形问题通常应该按下面顺序定位：

```text
设备树
  -> 驱动绑定
  -> /dev 节点
  -> 命令行工具验证
  -> Python / Qt 封装
```

## 备注

本仓库保存的是工程关键文件和移植过程，不是完整 SDK。完整源码建议从官方或上游仓库获取，然后套用本仓库中的配置、设备树和部署说明。
