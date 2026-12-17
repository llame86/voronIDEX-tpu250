# 恢复手册：SD 卡挂掉后如何在新设备上重建

> 目标：拿到一张新 SD 卡（或新树莓派）后，按本文顺序操作，最终得到一台行为与备份时一致的 voronIDEX-tpu250。
> 预计耗时：系统与软件 40~60 分钟 + 校准 1~2 小时。
> 原则：**先锁版本、再放配置、最后校准**。跳步或先升级再恢复配置是最常见的翻车原因。

---

## 步骤 0 · 需要提前准备好的东西

- 新 SD 卡（≥16G，推荐 A2 工业级/TLC，别再买单薄的杂牌卡）
- 一台可用的树莓派（若原板子也一起坏，需同型号或兼容型号）
- 本仓库的完整内容（`git clone` 或下载 zip 拷到 U 盘）
- 打印机的接线照片/记录：主控 USB 线、CAN 适配器 USB、两个工具头 CAN 线、8 个电机、限位、加热棒与热敏电阻
- **CAN 适配器的 CAN_H/CAN_L 不要接反**，且总线上要有 120Ω 终端电阻（两端各一个）

---

## 步骤 1 · 刷系统

1. 用 Raspberry Pi Imager 刷 **Raspberry Pi OS (64-bit 或 32-bit) / Debian 13 trixie**。
   - 原机是 `armv7l`（32 位用户态），但 Klipper 配置与架构无关，64 位也能跑；想完全对齐就选 32 位。
2. Imager 的"自定义"里预先设置：
   - 主机名 `voron-trident300`（可选）
   - 用户名 **`pi`**（配置里到处是 `/home/pi/...` 绝对路径，**不要改成别的用户名**，否则要全局改路径）
   - WiFi 与 SSH（开启密码登录）
3. 首次启动后：

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y git curl nginx python3-venv python3-pip
sudo raspi-config          # 可选：本地化、时区 Asia/Shanghai
```

---

## 步骤 2 · 安装 Klipper 全家桶并锁定版本

推荐用 KIAUH（原机就是 KIAUH 装的，`~/kiauh`）：

```bash
cd ~ && git clone https://github.com/dw-0/kiauh.git
./kiauh/kiauh.sh
```

按菜单依次安装 **Klipper → Moonraker → Fluidd → KlipperScreen**（安装位置全部用默认：`~/klipper`、`~/moonraker`、`~/printer_data`、`~/fluidd`）。

安装完成后**立刻锁版本**（这一步最重要，新版本可能不再兼容本仓库的 15 个自定义模块）：

```bash
cd ~/klipper        && git checkout 461c4e3722c3a897fba1c6b3f0780a5315043842
cd ~/moonraker      && git checkout 9e676eba6b02661a4dfa3ec6e7ac3f3504498e6d
cd ~/KlipperScreen  && git checkout f2eb6919c0fcbcd4bab91ba59a5708415963d2ac

# 关掉 Moonraker 的自动更新提醒（本机 update_manager 已设 refresh_interval: 168）
```

KlipperScreen 需要额外系统依赖，若屏幕起不来，用其自带脚本补齐：

```bash
cd ~/KlipperScreen && ./scripts/KlipperScreen-install.sh
```

nav 到 z_calibration 插件（Z 校准）：

```bash
cd ~ && git clone https://github.com/protoloft/klipper_z_calibration.git
cd klipper_z_calibration && git checkout 374d487feabe738e910b1b1d2f68ceaf3742a235
./install.sh          # 会把 z_calibration.py 软链进 ~/klipper/klippy/extras/
```

---

## 步骤 3 · 还原配置

把本仓库内容拷到机器上（例如 U 盘挂载到 `/media/pi/USB`）：

```bash
# 1) 备份 KIAUH 生成的原始配置（printer.cfg 只是模板示例）
mv ~/printer_data/config ~/printer_data/config.kiauh-default

# 2) 整体还原配置目录
cp -a /media/pi/USB/voronIDEX-tpu250/config ~/printer_data/config

# 3) 清掉历史备份文件（可选，但建议保留以便对照，不要误当主配置读取）
#    *.bak / *.bak-* / _archive-* 都不会被 [include] 引用，留着无害

# 4) 权限（Moonraker 需要能读写配置）
chown -R pi:pi ~/printer_data/config
chmod 644 ~/printer_data/config/*.cfg ~/printer_data/config/*.conf
```

`moonraker.conf` 已包含在 `config/` 内，Moonraker 默认读取 `~/printer_data/config/moonraker.conf`，**不需要**再单独放一份。

---

## 步骤 4 · 还原 15 个自定义 Klipper 模块

```bash
cp /media/pi/USB/voronIDEX-tpu250/plugins/klipper/klippy/extras/*.py  ~/klipper/klippy/extras/
cp /media/pi/USB/voronIDEX-tpu250/plugins/klipper/klippy/extras/*.cfg ~/klipper/klippy/extras/

# z_calibration.py 原本是软链，install.sh 已建好；如需手工重建：
ln -sf /home/pi/klipper_z_calibration/z_calibration.py ~/klipper/klippy/extras/z_calibration.py

# 校验：把工程里的 15 个文件名和实际目录对一遍
ls ~/klipper/klippy/extras/ | grep -E "tool|autotune|cartographer|led_effect|multi_fan|bed_thermal|z_calibration|manual_rail|rounded_path"
```

> 这些文件在原机的 `~/klipper` 仓库里是 **untracked（未提交）** 状态，所以 `git clone klipper` 不会带出来，必须手工拷。

---

## 步骤 4b · 还原 KlipperScreen 的本地修改（2026-12-16 起必须）

```bash
# 三个被改过的文件（相对锁定 commit f2eb6919）
cp -a /media/pi/USB/voronIDEX-tpu250/plugins/KlipperScreen/screen.py            ~/KlipperScreen/screen.py
cp -a /media/pi/USB/voronIDEX-tpu250/plugins/KlipperScreen/panels/job_status.py ~/KlipperScreen/panels/job_status.py
cp -a /media/pi/USB/voronIDEX-tpu250/plugins/KlipperScreen/panels/zcalibrate.py ~/KlipperScreen/panels/zcalibrate.py
sudo systemctl restart KlipperScreen    # 仅新设备恢复时执行
# 或者用补丁：cd ~/KlipperScreen && git apply .../plugins/KlipperScreen/klipperscreen-f2eb6919-changes.patch
```

不改这三个文件的话：KlipperScreen 里「小球-床距标定」面板打不开 / 仍发旧的 Z 校准指令。详见 [`plugins/KlipperScreen/README.md`](../plugins/KlipperScreen/README.md)。

---

## 步骤 5 · 还原系统级配置

```bash
# 5.1 CAN 网卡（关键：Klipper 起之前必须先把 can0 拉起来）
sudo cp /media/pi/USB/voronIDEX-tpu250/system/can0-setup.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable can0-setup.service

# 5.2 三个服务单元（如果 KIAUH 生成的与备份不一致，用备份覆盖）
sudo cp /media/pi/USB/voronIDEX-tpu250/systemd/klipper.service        /etc/systemd/system/
sudo cp /media/pi/USB/voronIDEX-tpu250/systemd/moonraker.service      /etc/systemd/system/
sudo cp /media/pi/USB/voronIDEX-tpu250/systemd/KlipperScreen.service  /etc/systemd/system/
sudo systemctl daemon-reload

# 5.3 服务环境变量
cp /media/pi/USB/voronIDEX-tpu250/systemd/printer_data/klipper.env     ~/printer_data/
cp /media/pi/USB/voronIDEX-tpu250/systemd/printer_data/moonraker.env   ~/printer_data/

# 5.4 /etc/modules（确认 gs_usb 已加，否则 can0 不会出现）
cat /media/pi/USB/voronIDEX-tpu250/system/modules      # 与本机 sudo nano /etc/modules 对比

# 5.5 nginx 站点（Fluidd 的 80 端口）
sudo cp /media/pi/USB/voronIDEX-tpu250/system/nginx-fluidd /etc/nginx/sites-available/fluidd
sudo ln -sf /etc/nginx/sites-available/fluidd /etc/nginx/sites-enabled/fluidd
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl restart nginx

# 5.6 Moonraker 允许代理的服务清单
cp /media/pi/USB/voronIDEX-tpu250/system/moonraker.asvc ~/printer_data/

# 5.7 boot 配置（CAN 适配器/USB 电源相关，逐项对比后再合并，不要直接覆盖）
diff -u /boot/firmware/config.txt  /media/pi/USB/voronIDEX-tpu250/boot/config.txt
```

> `/boot/firmware/config.txt` 与 `cmdline.txt` 只做**对比参考**：新系统版本不同，直接覆盖可能起不来。按 diff 把差异行（如 `dtparam`、`usb_max_current_enable`、串口/SSH 开关）手工加到新文件里。

---

## 步骤 6 · 重建 Python 依赖

KIAUH 建的 venv 通常已装好基础依赖，差异项按锁定清单补：

```bash
# 参考清单（只装缺失的，不要无脑 -r，可能破坏 KIAUH 已装版本）
cat /media/pi/USB/voronIDEX-tpu250/docs/pip-freeze-klippy.txt
cat /media/pi/USB/voronIDEX-tpu250/docs/pip-freeze-moonraker.txt
cat /media/pi/USB/voronIDEX-tpu250/docs/pip-freeze-klipperscreen.txt

# 关键差异：Cartographer 插件必须单独装
~/klippy-env/bin/pip install cartographer3d-plugin==1.9.0

# 校验关键依赖
~/klippy-env/bin/python -c "import can, serial, cffi, greenlet; print('klippy env ok')"
```

---

## 步骤 7 · 固件烧录（换主板/换工具头必做）

本仓库**没有** Klipper 固件编译产物（原机未保留 `.config`），需按下面参数重新编译：

| MCU | 目标 | 参数（`make menuconfig`） | 烧录方式 |
|---|---|---|---|
| 主板 stm32f446 | `stm32f446xx` | Micro-controller Architecture: **STMicroelectronics STM32**；Processor model: **STM32F446**；Bootloader offset: **32KiB bootloader**；Clock Reference: **8 MHz crystal**；Communication: **USB (on PA11/PA12)** | SD 卡拷 `out/klipper.bin` 改名 `firmware.bin` 放 `/boot/firmware` 后重启主板，或 DFU |
| EBBCanL / EBBCanR | stm32g0b1 | **STM32G0B1**；Bootloader: **8KiB bootloader**；Clock: **8 MHz crystal**；Communication: **CAN bus (on PB0/PB1)**，`CAN bus speed: 1000000` | `flash_can.py`（见下） |
| Cartographer | 成品固件 | — | 用官方工具更新 |

> 上面主板/工具头的型号是从 `[mcu]` 的 `stm32f446xx` 推断 + EBB 系列常见配置；**如果与实物不符，以丝印型号和原厂 cfg 为准**。烧错变砖可救，但要用 DFU/BOOT0 跳线，先确认再刷。

CAN 工具头固件烧录 / 查 UUID：

```bash
# 查询总线上所有 CAN 设备 UUID
~/klippy-env/bin/python ~/klipper/lib/canboot/flash_can.py -q

# 把 UUID 写进 printer.cfg
nano ~/printer_data/config/printer.cfg   # [mcu EBBCanL] / [mcu EBBCanR] / [mcu cartographer]
```

**新硬件的 UUID 一定和备份里的不同**（`85c892cb6f52` / `c6f1a775000c` / `92678e629fa8`），必须替换。主板若是新板，`/dev/serial/by-id/` 也会变：

```bash
ls -l /dev/serial/by-id/*        # 用实际输出替换 printer.cfg 里 [mcu] serial:
```

---

## 步骤 8 · 首次开机验证

```bash
sudo systemctl enable --now can0-setup klipper moonraker KlipperScreen
ip -br a | grep can0                 # 应为 UP
systemctl status klipper --no-pager  # 应为 active (running)
tail -50 ~/printer_data/logs/klippy.log
journalctl -u moonraker -n 50 --no-pager
```

浏览器打开 `http://<新IP>/`（Fluidd）与 `http://<新IP>:7125/`（Moonraker）。

Klipper 启动成功后的自查清单：

- [ ] 无 `Option 'xxx' is not valid` / `Section 'xxx' not found`（说明插件或 include 缺失）
- [ ] `MCU 'EBBCanL'` / `'EBBCanR'` / `'cartographer'` 三个都 `mcu ... config` 成功
- [ ] `adxl345` / `adxl345 R` 已加载（`ACCELEROMETER_QUERY` 能返回数据）
- [ ] 控制台 `STATUS` 里 `idle_timeout: 1800`、`kinematics: hybrid_corexy`
- [ ] KlipperScreen 亮屏，更多设置里有"小球对刀"
- [ ] `M605` 三种模式（primary/copy/mirror）可切换而不报错
- [ ] 无 CAN 掉线（`canbus` 错误计数为 0，必要时 `ip -s link show can0`）

---

## 步骤 9 · 校准顺序（务必按顺序）

> **2026-12-16 起 Z 归零走小球开关 `^PG10`**，第 4 步之后请用 `BALL_Z_CALIBRATE`（KlipperScreen「小球-床距标定」面板）确定 `stepper_z.position_endstop`，不要再套用 Cartographer 的 Z offset 流程。

1. `PID_CALIBRATE HEATER=heater_bed TARGET=60` → `SAVE_CONFIG`
2. `PID_CALIBRATE HEATER=extruder TARGET=200` → `SAVE_CONFIG`
3. `PID_CALIBRATE HEATER=extruder1 TARGET=200` → `SAVE_CONFIG`
4. `Z_TILT_ADJUST`（先 `G28`），确认三个 Z 点位置与 `z_positions` 一致
5. **小球-床距标定**：`BALL_Z_CALIBRATE`（或面板按钮）→ 面板 TESTZ 把喷嘴降到刚好接触床面 → 接受 → `SAVE_CONFIG`（本机实测值 `position_endstop = 1.100`）
6. Cartographer：`CARTOGRAPHER_CALIBRATE` → `SAVE_CONFIG`（touch 模式，注意喷嘴温度限制 180℃）
7. `BED_MESH_CALIBRATE` 生成网床
8. 输入整形：`SHAPER_CALIBRATE`（左右头分别用 `adxl345` / `adxl345 R`，可加 `AXIS=`）
9. **双头对刀**：`BALL_APPROACH` 预览 → 确认喷嘴正对小球 → `CALIBRATE_TOOL_OFFSETS` → `save_offsets_to_disk`
10. 打第一层测试件，微调 Z offset / `t1_offset_z`

> 第 9 步依赖 `nozzle_align.cfg` 里的小球坐标（`_BALL.x/y`，若 `idex-variables.cfg` 里有 `ball_x/ball_y` 会自动恢复）与相机参数（KTAMV 段），若相机位置变了，需重新 `CALIB_CAMERA_KTAMV`。小球物理位置动过之后，把 `_BALL.z` 按实测改写（本机 2026-12-15 对刀器下降 3mm：`4.0 → 1.0`）。

---

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `can0` 起不来 / 没有 can0 | gs_usb 模块没加载、适配器没插好、`/etc/modules` 缺项 | `lsmod \| grep gs_usb`，`sudo modprobe gs_usb`，检查 `system/modules` |
| `Unable to connect` + `MCU 'EBBCanL' shutdown` | canbus_uuid 未改 / 波特率不匹配 / 终端电阻缺失 | 用 `flash_can.py -q` 重新查 UUID，确认 `bitrate 1000000` |
| Klipper 报某模块 `not found` | 15 个自定义模块漏拷 | 回到步骤 4 补齐 |
| `Section 'gcode_macro xxx' not found` | 某个 `[include]` 的 cfg 没放进来 | 对照 `config/printer.cfg` 130~139 行的 include 列表 |
| KlipperScreen 白屏/黑屏 | 缺 GTK 依赖或服务未启用 | 跑 `KlipperScreen-install.sh`，`journalctl -u KlipperScreen` |
| Moonraker 502 | nginx 未指向 `~/fluidd` | 检查 `/etc/nginx/sites-enabled/fluidd` 的 root 路径 |
| 打印中途 CAN 报错 | SD 卡/供电不稳、CAN 线松动 | 换卡、检查 24V 与工具头拖链线 |

---

## 恢复完成后的收尾

```bash
# 记录新机器的实际版本，若与备份不同请更新 README 的版本表
cd ~/klipper && git log -1 --format=%H
cd ~/moonraker && git log -1 --format=%H
cd ~/KlipperScreen && git log -1 --format=%H
cd ~/klipper_z_calibration && git log -1 --format=%H

# 把新产生的 config（含 SAVE_CONFIG 写入的 [include] 段）拉回本地仓库再提交
```
