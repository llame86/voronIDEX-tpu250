# voronIDEX-tpu250

Voron Trident 300 改装 IDEX 双头（TPU 250）打印机的 Klipper 配置与插件离线备份仓库。

本仓库用于 **SD 卡损坏后在新设备上重建整机软件环境**，包含 Klipper / Moonraker / KlipperScreen 的自定义插件、全部 `printer_data/config` 配置文件、systemd 单元、主机系统配置以及版本锁定信息。

> 备份方式：通过 SSH 只读拉取，**未重启、未改动打印机上任何服务或文件**。

---

## 一、备份快照

| 项目 | 值 |
|---|---|
| 备份时间 | 2026-12-14 15:5x (GMT+8) |
| 主机名 | `voron-trident300` |
| 局域网地址 | `172.16.50.197`（wlan0，/23） |
| 系统 | Raspbian GNU/Linux 13 (trixie) / Debian 13.6 / armv7l |
| 内核 | 6.18.50+rpt-rpi-v7 |
| 登录用户 | `pi`（密码在仓库之外另行保管） |
| 存储 | `/dev/mmcblk0p2` 14G，已用 8.3G（63%），SD 卡，已知不稳定 |

### 软件版本（务必按此版本恢复）

| 组件 | 版本 / 提交 |
|---|---|
| Klipper | `v0.13.0-786-g461c4e3722c3a897fba1c6b3f0780a5315043842` (`461c4e37`, 2026-10-01) |
| Moonraker | `v0.11.0-3-g9e676eb` (`9e676eba6b02661a4dfa3ec6e7ac3f3504498e6d`, 2026-09-28) |
| KlipperScreen | `f2eb6919c0fcbcd4bab91ba59a5708415963d2ac` (2026-10-02) |
| klipper_z_calibration | `374d487feabe738e910b1b1d2f68ceaf3742a235` (protoloft/klipper_z_calibration) |
| cartographer3d-plugin | `1.9.0`（装在 klippy-env 内） |
| 前端 | Fluidd（nginx 提供 80 端口静态站点）+ Moonraker 7125 |

### 微控制器

| MCU | 连接 | 标识 |
|---|---|---|
| 主控（Octopus 类，stm32f446xx） | USB | `/dev/serial/by-id/usb-Klipper_stm32f446xx_22004D000451313133353932-if00` |
| `EBBCanL`（左工具头） | CAN 1Mbps | `canbus_uuid: 85c892cb6f52` |
| `EBBCanR`（右工具头） | CAN 1Mbps | `canbus_uuid: c6f1a775000c` |
| `cartographer`（CAN 扫描/接触式探针） | CAN 1Mbps | `canbus_uuid: 92678e629fa8` |

CAN 由 USB `gs_usb`（Geschwister Schneider / CANable 类）适配器提供，速率 1 000 000，`txqueuelen 1024`，由 `can0-setup.service` 开机配置。

### 机械与运动

- 机型：Voron Trident 300 框架，改装为 **IDEX**（`kinematics: hybrid_corexy` + `[dual_carriage]`）
- 行程：X `-50 → 300`，Y `-1 → 250`（TPU 250 专用床面尺寸）
- Z：三 Z 丝杆 + `z_tilt`（`z_positions` 已按加长行程改过，非标准 Trident 数值）
- 双热端：`extruder`(左, EBB36/EBBCanL) + `extruder1`(右, EBBCanR)，各配 ADXL345 用于输入整形
- 调平：Cartographer CAN 探针（`[cartographer]`，`calibration_method: touch`）
- 对刀：`nozzle_align.cfg` + KlipperScreen 中文"小球对刀"菜单（`CALIBRATE_TOOL_OFFSETS` / `BALL_APPROACH` / `BALL_QUERY`）
- **Z 归零（2026-12-16 起）**：`stepper_z` 的 `endstop_pin` 由 `probe:z_virtual_endstop` 改为小球对刀器实体开关 `^PG10`，`position_endstop` 即"小球触发时喷嘴距床面"；`homing_override` 里 Z 归零改为 T0 加热 150°C + 擦嘴 + 小球两次压球；KlipperScreen 新面板"小球-床距标定"（`BALL_Z_CALIBRATE`）负责标定并 `SAVE_CONFIG`

详细引脚与宏清单见 [`docs/HARDWARE.md`](docs/HARDWARE.md)，版本变更见 [`docs/CHANGELOG.md`](docs/CHANGELOG.md)。

---

## 二、仓库结构

```
voronIDEX-tpu250/
├── config/                      # → ~/printer_data/config/  （整目录还原）
│   ├── printer.cfg              # 主配置（含全部 include）
│   ├── IDEX_mode.cfg            # IDEX 双头模式 / 换头 / M605
│   ├── nozzle_align.cfg         # 双喷嘴小球对刀
│   ├── klicky-probe-for_Trident.cfg
│   ├── klicky-z-calibration.cfg
│   ├── SB_leds.cfg / led_effect.cfg / nozzle_clean.cfg / tmc-autotune.cfg
│   ├── ktamv-macros.cfg / orca_compat.cfg / mainsail.cfg / fluidd.cfg
│   ├── toolchanger.cfg / idex-variables.cfg
│   ├── moonraker.conf           # → 同时被 Moonraker 读取
│   ├── KlipperScreen.conf
│   ├── *.bak*                   # 历史备份，仅作参考，勿覆盖主文件
│   └── _archive-20261212-201024/  # 打印机上 20261212-201024.zip 的解包内容
├── plugins/
│   ├── klipper/klippy/extras/   # 15 个自定义/第三方 Klipper 模块 → ~/klipper/klippy/extras/
│   ├── klipper_z_calibration/   # protoloft/klipper_z_calibration 源码（z_calibration.py）
│   └── KlipperScreen/           # 改过的 screen.py / panels/job_status.py / panels/zcalibrate.py
│                                # + klipperscreen-f2eb6919-changes.patch（相对锁定版本的 diff）
├── systemd/                     # klipper / moonraker / KlipperScreen 服务单元 + *.env
├── system/                      # can0-setup.service、nginx(fluidd)、dhcpcd.conf、/etc/modules
├── boot/                        # /boot/firmware/config.txt、cmdline.txt
├── local-scripts/               # 机器上 ~/ 的调试脚本（CAN 抓包、床网校验、校零辅助等）
│                                # + cartographer_calib_20261215/（Cartographer 温度标定 CSV）
├── docs/                        # 恢复手册、硬件清单、更新日志、依赖锁定、运行快照、MANIFEST
├── restore.sh                   # 半自动恢复脚本（带 --dry-run）
└── README.md
```

### `plugins/KlipperScreen/` 三个改过的文件

原机 `~/KlipperScreen` 在 `f2eb6919` 之上有本地修改（**未提交**），恢复时要覆盖回去：

| 文件 | 改动 |
|---|---|
| `panels/zcalibrate.py` | **重写**：改成"小球-床面距离标定"面板，开始标定发 `BALL_Z_CALIBRATE`，用 TESTZ 手动对零后接受并 SAVE_CONFIG |
| `screen.py` | 面板路由/交互配套改动 |
| `panels/job_status.py` | Z offset 显示/保存相关小改 |

`klipperscreen-f2eb6919-changes.patch` 是针对锁定 commit `f2eb6919` 的完整 `git diff`，也可用 `git apply` 还原（详见 `plugins/KlipperScreen/README.md`）。

### `plugins/klipper/klippy/extras/` 自定义模块清单

| 文件 | 用途 |
|---|---|
| `tool.py`, `toolchanger.py`, `tool_probe.py`, `tool_probe_endstop.py`, `tools_calibrate.py` | 双头工具切换 / 工具坐标 / 工具探针 |
| `autotune_tmc.py`, `motor_constants.py`, `motor_database.cfg` | TMC 自动调参（配合 `tmc-autotune.cfg`） |
| `cartographer.py` | Cartographer CAN 探针驱动 |
| `led_effect.py`, `multi_fan.py` | 灯效、多风扇扩展 |
| `bed_thermal_adjust.py` | 热床热膨胀补偿 |
| `z_calibration.py` | Z 校准（**软链接**到 `~/klipper_z_calibration/z_calibration.py`） |
| `manual_rail.py`, `rounded_path.py` | 手动导轨、路径圆角 |

`z_calibration.py` 在原机上是指向 `/home/pi/klipper_z_calibration/z_calibration.py` 的软链接，原始目标记录在 `z_calibration.py.symlink`；恢复时用 `ln -sf` 重新链接或直接复制。

---

## 三、恢复流程（摘要）

完整步骤见 **[`docs/RESTORE.md`](docs/RESTORE.md)**，五步概览：

1. 新卡刷 Raspberry Pi OS（Debian 13 / trixie），建用户 `pi`；
2. 用 KIAUH 装 Klipper / Moonraker / Fluidd / KlipperScreen，并 **checkout 到上表锁定的 commit**；
3. 还原 `config/` 到 `~/printer_data/config/`，`plugins/klipper/klippy/extras/*` 到 `~/klipper/klippy/extras/`，`plugins/KlipperScreen/` 三个文件覆盖到 `~/KlipperScreen/` 对应位置；
4. 安装 `can0-setup.service`、nginx 站点、`/etc/modules`、`boot/config.txt` 差异项；
5. 重建 python 环境依赖（`docs/pip-freeze-*.txt`），`systemctl enable --now can0-setup klipper moonraker KlipperScreen`。

⚠️ 换新主板/新工具头后，`/dev/serial/by-id` 与各 `canbus_uuid` 必然变化，必须用 `ls /dev/serial/by-id/*` 和 `~/klippy-env/bin/python ~/klipper/lib/canboot/flash_can.py -q` 重新查询并改 `printer.cfg`。

---

## 四、本仓库**没有**包含的内容

| 缺失项 | 原因 / 补救 |
|---|---|
| Klipper 固件编译配置（`~/klipper/.config`、`out/klipper.bin`） | 原机 **没有** 编译目录（未在本机 `make`），固件是外部编译后刷入的。需要时按 `docs/HARDWARE.md` 的 MCU 型号重新 `make menuconfig`。 |
| Moonraker 数据库、打印历史、gcode 文件 | 与恢复无关，且体积大 |
| `~/voron-backup/*.tar.gz`、旧 `config.bak-*` | 同盘旧备份，无跨设备价值 |
| WiFi 密码、SSH 私钥、Moonraker API Key | 敏感信息，不入库；`moonraker.uuid`/`asvc` 仅作参考 |
| Crowsnest / 摄像头 | 原机 crowsnest 为 inactive，仅保留 `camera` 相关宏 |
| AFC（自动换料）面板 | 原机 `~/KlipperScreen/panels/AFC.py` 是**已失效的软链接**（目标 `/home/peng/AFC-Klipper-Screen-Add-On/` 不存在），故未备份，恢复时无需处理 |

---

## 更新记录

| 提交 | 日期 | 内容 |
|---|---|---|
| 本次更新 | 2026-12-17 | **更新了小球 Z 归零**：Z 归零改用小球对刀器开关 `^PG10`（`stepper_z.endstop_pin`），新增 `BALL_Z_CALIBRATE` / `_BALL_CENTER_SAVE` / `_load_ball_center`，`homing_override` 改为 150°C 清嘴+两次压球，KlipperScreen 面板改为"小球-床距标定"，`START_PRINT` 增加复压小球，`PURGE_TOOL` 划线移到热床外，`_BALL` 球心改为可持久化（`ball_x/ball_y`），`t1_offset_*` 重新对刀。详见 [`docs/CHANGELOG.md`](docs/CHANGELOG.md) |
| `62a79946` | 2026-12-14 | 首次全量备份：config、15 个 klippy extras、z_calibration、systemd/nginx/boot、docs、restore.sh |

---

## 五、维护建议

- 每次改完 `printer.cfg` 系列配置后，把 `config/` 整目录重新拉取并提交一次，commit message 写清改了什么（例：`更新了小球z归零`）。
- **不要**把本仓库 clone 到打印机 SD 卡上再在卡上编辑——双向同步容易产生冲突；建议"改机器 → 拉回本地 → 提交"。
- 推送步骤（本机执行）：

```bash
# 1) 拉取最新（覆盖本地工作区）
python _tools/refresh.py
# 2) 本地提交
cd voronIDEX-tpu250 && git add -A && git commit -m "更新了小球z归零"
# 3) 走 REST API 推送（新增 blob，父提交接在远端 main 上；需 GH_TOKEN）
GH_TOKEN=<PAT> python _tools/api_push.py voronIDEX-tpu250 llame86 voronIDEX-tpu250 main
```

> 注意：`api_push.py` 每次推送都会把**整个工作区**作为新 tree 提交（父提交为远端 `main`），历史保留、旧文件不删；工作区里没有的文件不会出现在新 tree 里，所以别在本地随意删文件。

- SD 卡不稳定：若出现 `klippy.log` 里 `Unable to open`、配置读取异常、突然只读，先换卡，再按 `docs/RESTORE.md` 恢复。

---

*初始备份 2026-12-14 通过 SSH 只读采集；2026-12-17 增量更新（小球 Z 归零）。全程未重启打印机、未修改打印机端文件。*
