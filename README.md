# Lichee Zero V3s Multimedia Terminal

这是一个基于 Lichee Pi Zero / Allwinner V3s 的嵌入式 Linux 多媒体终端工程。


## 硬件与系统

硬件：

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
  应用层工程。

notes/
  移植和调试笔记。


```


## 内核与显示框架

当前 ILI9341 小屏采用的是 DRM tiny 框架。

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

## 备注

本仓库保存的是工程关键文件和移植过程，不是完整 SDK。完整源码建议从官方或上游仓库获取，然后套用本仓库中的配置、设备树和部署说明。
