# 1. SPI 屏幕驱动

> 目标：在全志 V3s / Lichee Pi Zero 上驱动 SPI 接口的 ILI9341 LCD 屏幕，并理解 framebuffer 路线与 DRM 路线的区别和切换方法。

---

## 1. 当前结论

本项目的 ILI9341 SPI 屏已经验证过两条路线：

| 路线 | 驱动 | 设备节点 | 典型日志 |
| --- | --- | --- | --- |
| framebuffer / fbtft | `fb_ili9341` | `/dev/fb0` | `fb_ili9341 frame buffer` |
| DRM / TinyDRM | `ili9341` | `/dev/dri/card0`，同时可生成 `/dev/fb0` | `[drm] Initialized ili9341`、`ili9341drmfb` |

注意：DRM 路线下看到 `/dev/fb0` 是正常的，它来自 DRM 的 fbdev 兼容层，不代表又切回了老式 fbtft。

判断当前是否为 DRM：

```sh
ls /dev/dri
dmesg | grep -Ei "drm|ili9341|mipi|spi"
cat /proc/fb
```

DRM 成功时应看到类似：

```text
/dev/dri/card0
[drm] Initialized ili9341 1.0.0 20180514 for spi0.0 on minor 0
ili9341 spi0.0: fb0: ili9341drmfb frame buffer device
```

framebuffer / fbtft 成功时应看到类似：

```text
graphics fb0: fb_ili9341 frame buffer, 240x320
cat /proc/fb
0 fb_ili9341
```

---

## 2. 驱动链路

SPI 屏幕的基本链路：

```text
应用程序 / 测试命令
  -> /dev/fb0 或 /dev/dri/card0
  -> ILI9341 显示驱动
  -> SPI 子系统
  -> sun6i/sun8i SPI 主控驱动
  -> V3s SPI0 引脚
  -> ILI9341 屏幕控制器
```

V3s 的 SPI0 控制器设备树 compatible 是：

```dts
compatible = "allwinner,sun8i-h3-spi";
```

Linux 5.4.31 中由这个驱动匹配：

```text
drivers/spi/spi-sun6i.c
CONFIG_SPI_SUN6I=y
```

menuconfig 中对应选项是：

```text
Device Drivers  --->
    [*] SPI support  --->
        <*> Allwinner A31 SPI controller
```

---

## 3. 硬件连接

当前屏幕关键连接：

| 信号 | V3s 引脚 | 设备树写法 | 说明 |
| --- | --- | --- | --- |
| SPI0 | `PC0`、`PC1`、`PC2`、`PC3` | `spi0_pins` | SPI0 复用引脚 |
| DC | `PE16` | `<&pio 4 16 GPIO_ACTIVE_HIGH>` | 数据/命令选择 |
| RESET | `PE17` | framebuffer 路线曾用 `GPIO_ACTIVE_LOW`，DRM 需按实际模块测试 | 屏幕复位 |

GPIO 编号说明：

```text
<&pio 4 16 GPIO_ACTIVE_HIGH>
       | |
       | +-- 第 16 号脚
       +---- 第 4 组 GPIO，即 PE
```

所以：

```text
PE16 = <&pio 4 16 ...>
PE17 = <&pio 4 17 ...>
```

---

## 4. 内核配置

进入内核目录：

```bash
cd ~/V3s/kernel/linux-5.4.31
v3s_env
make ARCH=arm menuconfig
```

如果没有 `v3s_env`：

```bash
make ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- menuconfig
```

### 4.1 SPI 主控

必须开启：

```text
Device Drivers  --->
    [*] SPI support  --->
        <*> Allwinner A31 SPI controller
```

对应配置：

```text
CONFIG_SPI=y
CONFIG_SPI_MASTER=y
CONFIG_SPI_SUN6I=y
```

可选打开用户态 SPI 测试：

```text
CONFIG_SPI_SPIDEV=y
```

### 4.2 DRM 路线

DRM ILI9341 路线需要：

```text
Device Drivers  --->
    Graphics support  --->
        <*> Direct Rendering Manager
        <*> DRM support for ILI9341 display panels
        [*] Enable legacy fbdev support for your modesetting driver
```

对应配置：

```text
CONFIG_DRM=y
CONFIG_DRM_MIPI_DBI=y
CONFIG_DRM_KMS_HELPER=y
CONFIG_DRM_FBDEV_EMULATION=y
CONFIG_TINYDRM_ILI9341=y
```

DRM ILI9341 源码位置：

```text
drivers/gpu/drm/tiny/ili9341.c
```

Linux 5.4.31 里这个驱动匹配的 compatible 是：

```dts
compatible = "adafruit,yx240qv29";
```

### 4.3 framebuffer / fbtft 路线

老式 fbtft 路线需要：

```text
Device Drivers  --->
    [*] Staging drivers  --->
        <*> Support for small TFT LCD display modules  --->
            <*> FB driver for the ILI9341 LCD Controller
```

对应配置：

```text
CONFIG_STAGING=y
CONFIG_FB_TFT=y
CONFIG_FB_TFT_ILI9341=y
```

fbtft ILI9341 源码位置：

```text
drivers/staging/fbtft/fb_ili9341.c
```

这个驱动匹配的 compatible 是：

```dts
compatible = "ilitek,ili9341";
```

---

## 5. 设备树配置

屏幕是板级外设，推荐写在：

```text
arch/arm/boot/dts/sun8i-v3s-licheepi-zero.dts
```

SPI0 控制器和 pinctrl 基础定义在：

```text
arch/arm/boot/dts/sun8i-v3s.dtsi
```

### 5.1 SPI0 引脚

当前项目实际 label 是 `spi0_pins`，不是 `spi0_pins_a`。写错会报：

```text
Reference to non-existent node or label "spi0_pins_a"
```

当前 `sun8i-v3s.dtsi` 中应为：

```dts
spi0_pins: spi0-pins {
	pins = "PC0", "PC1", "PC2", "PC3";
	function = "spi0";
	drive-strength = <30>;
	bias-pull-up;
};
```

`drive-strength = <30>;` 用于提高 SPI 引脚驱动能力。`bias-pull-up;` 可以让引脚空闲状态更稳定，尤其 CS 线保持高电平更重要。

### 5.2 framebuffer / fbtft 设备树

走 fbtft 时，`compatible` 使用：

```dts
compatible = "ilitek,ili9341";
```

示例：

```dts
&spi0 {
	pinctrl-names = "default";
	pinctrl-0 = <&spi0_pins>;
	status = "okay";

	ili9341@0 {
		compatible = "ilitek,ili9341";
		reg = <0>;
		spi-max-frequency = <32000000>;

		dc-gpios = <&pio 4 16 GPIO_ACTIVE_HIGH>;     /* PE16 */
		reset-gpios = <&pio 4 17 GPIO_ACTIVE_LOW>;   /* PE17 */

		spi-cpol;
		spi-cpha;
		bgr;
		fps = <30>;
		buswidth = <8>;
		status = "okay";
	};
};
```

验证成功时：

```sh
dmesg | grep -Ei "spi|ili|fbtft|fb"
ls /dev/fb*
cat /proc/fb
```

典型结果：

```text
graphics fb0: fb_ili9341 frame buffer, 240x320, 150 KiB video memory
/dev/fb0
0 fb_ili9341
```

### 5.3 DRM / TinyDRM 设备树

走 DRM 时，`compatible` 使用：

```dts
compatible = "adafruit,yx240qv29";
```

示例：

```dts
&spi0 {
	pinctrl-names = "default";
	pinctrl-0 = <&spi0_pins>;
	status = "okay";

	ili9341@0 {
		compatible = "adafruit,yx240qv29";
		reg = <0>;
		spi-max-frequency = <3000000>;

		dc-gpios = <&pio 4 16 GPIO_ACTIVE_HIGH>;      /* PE16 */
		reset-gpios = <&pio 4 17 GPIO_ACTIVE_HIGH>;   /* PE17 */

		spi-cpol;
		spi-cpha;
		rotation = <0>;
		status = "okay";
	};
};
```

说明：

| 属性 | framebuffer / fbtft | DRM / TinyDRM |
| --- | --- | --- |
| `compatible` | `"ilitek,ili9341"` | `"adafruit,yx240qv29"` |
| 旋转属性 | `rotate = <90>;` | `rotation = <90>;` |
| `fps` | fbtft 会解析 | TinyDRM ILI9341 不使用 |
| `buswidth` | fbtft 会解析 | TinyDRM ILI9341 不使用 |
| `/dev/fb0` | 原生 fbdev | DRM fbdev 兼容层 |
| DRM 节点 | 无 | `/dev/dri/card0` |

`reset-gpios` 的有效电平要结合实际屏幕模块测试。之前 fbtft 路线使用 `GPIO_ACTIVE_LOW` 能正常出图；切到 DRM 时如果白屏，可以优先尝试在 `GPIO_ACTIVE_HIGH` 和 `GPIO_ACTIVE_LOW` 之间切换。

---

## 6. 两种框架的切换过程

### 6.1 从 framebuffer 切到 DRM

1. 修改设备树 compatible：

```dts
compatible = "adafruit,yx240qv29";
```

2. 使用 DRM 的旋转属性：

```dts
rotation = <0>;
```

3. 保留 SPI0 和 GPIO：

```dts
pinctrl-0 = <&spi0_pins>;
dc-gpios = <&pio 4 16 GPIO_ACTIVE_HIGH>;
reset-gpios = <&pio 4 17 GPIO_ACTIVE_HIGH>;
```

4. 确认内核开启：

```text
CONFIG_DRM=y
CONFIG_DRM_FBDEV_EMULATION=y
CONFIG_TINYDRM_ILI9341=y
```

5. 建议关闭 fbtft ILI9341，避免两个驱动混用：

```text
CONFIG_FB_TFT_ILI9341=n
```

注意：即使不关闭 fbtft，只要 compatible 改成 `"adafruit,yx240qv29"`，通常也会由 DRM 的 `ili9341` 驱动绑定。

### 6.2 从 DRM 切回 framebuffer

1. 修改设备树 compatible：

```dts
compatible = "ilitek,ili9341";
```

2. 使用 fbtft 属性：

```dts
fps = <30>;
buswidth = <8>;
rotate = <90>;     /* 如果需要旋转 */
```

3. 确认内核开启：

```text
CONFIG_FB_TFT=y
CONFIG_FB_TFT_ILI9341=y
```

4. 可保留 DRM 配置，但为了路线清晰，建议一次只重点验证一种显示驱动。

---

## 7. 编译与部署

修改内核配置后重新编译内核：

```bash
cd ~/V3s/kernel/linux-5.4.31
make ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- -j12 uImage LOADADDR=0x41000040
sudo cp arch/arm/boot/uImage /tftpboot/
sync
```

修改 `.dts` 或 `.dtsi` 后重新编译设备树：

```bash
make ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- dtbs
sudo cp arch/arm/boot/dts/sun8i-v3s-licheepi-zero.dtb /tftpboot/
sync
```

U-Boot 中启动：

```bash
run bootcmd
```

当前常用 TFTP 启动链路：

```bash
tftp 0x41000000 uImage
tftp 0x41C00000 sun8i-v3s-licheepi-zero.dtb
bootm 0x41000000 - 0x41C00000
```

---

## 8. 启动后验证

### 8.1 确认设备树是否生效

```sh
ls /proc/device-tree/soc/spi@1c68000
cat /proc/device-tree/soc/spi@1c68000/status
cat /proc/device-tree/soc/spi@1c68000/ili9341@0/status
hexdump -C /proc/device-tree/soc/spi@1c68000/ili9341@0/compatible
```

### 8.2 确认 SPI 设备

```sh
ls /sys/bus/platform/devices | grep 1c68000
ls /sys/bus/spi/devices
ls /sys/bus/spi/drivers
```

正常至少应看到：

```text
1c68000.spi
spi0.0
```

### 8.3 判断 framebuffer 路线

```sh
dmesg | grep -Ei "fbtft|fb_ili9341|fb0"
ls /dev/fb*
cat /proc/fb
```

典型结果：

```text
graphics fb0: fb_ili9341 frame buffer
0 fb_ili9341
```

### 8.4 判断 DRM 路线

```sh
ls /dev/dri
dmesg | grep -Ei "drm|ili9341|mipi|spi"
cat /proc/fb
```

典型结果：

```text
card0
[drm] Initialized ili9341 1.0.0 20180514 for spi0.0 on minor 0
ili9341 spi0.0: fb0: ili9341drmfb frame buffer device
0 ili9341drmfb
```

---

## 9. 简单刷屏测试

随机噪点：

```sh
cat /dev/urandom > /dev/fb0
```

清屏：

```sh
dd if=/dev/zero of=/dev/fb0 bs=153600 count=1
```

ILI9341 屏幕大小为：

```text
240 x 320 x 16bit = 153600 bytes
```

如果 Buildroot 中带 FFmpeg，可以尝试：

```sh
ffmpeg -re -i test.avi -vf "scale=240:320:flags=neighbor" -pix_fmt rgb565le -f fbdev /dev/fb0
```

---

## 10. 常见问题

### 10.1 编译报 `spi0_pins_a` 不存在

报错：

```text
Reference to non-existent node or label "spi0_pins_a"
```

原因：当前项目实际 label 是 `spi0_pins`。

修正：

```dts
pinctrl-0 = <&spi0_pins>;
```

### 10.2 背光亮但白屏

优先检查：

1. `dc-gpios` 是否接线正确。
2. `reset-gpios` 有效电平是否正确，重点在 `GPIO_ACTIVE_LOW` 和 `GPIO_ACTIVE_HIGH` 之间测试。
3. `spi-max-frequency` 是否过高，可先降到 `3000000` 或 `8000000`。
4. `spi-cpol` / `spi-cpha` 是否符合屏幕模块要求。
5. 新 `.dtb` 是否已经复制到 `/tftpboot/`。

白屏通常说明背光供电正常，但 ILI9341 没有完成初始化，重点看 SPI 通信、RESET、DC。

### 10.3 没有 `/dev/fb0`

检查：

```sh
dmesg | grep -Ei "ili9341|spi|drm|fb|fbtft"
ls /sys/bus/spi/devices
ls /sys/bus/spi/drivers
```

可能原因：

- 设备树 compatible 和驱动不匹配。
- ILI9341 驱动没有编进当前运行的 `uImage`。
- 更新了 `.dtb` 但没有更新 `/tftpboot/uImage`。
- 更新了文件但 U-Boot 仍加载旧文件名。

### 10.4 有 `/dev/fb0`，但不知道是不是 DRM

不要只看 `/dev/fb0`。DRM 也可能通过 fbdev emulation 生成 `/dev/fb0`。

判断依据：

```sh
ls /dev/dri
cat /proc/fb
dmesg | grep -Ei "drm|fb_ili9341|ili9341drmfb"
```

如果有 `/dev/dri/card0`，并且 `/proc/fb` 是 `ili9341drmfb`，就是 DRM。

如果 `/proc/fb` 是 `fb_ili9341`，就是 fbtft framebuffer。


