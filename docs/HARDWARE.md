# 硬件与配置清单（voronIDEX-tpu250）

来源：`config/printer.cfg` 及各个 `include` 文件，备份时间 2026-12-14。

## 1. 运动学

```
[printer]
kinematics: hybrid_corexy     # Trident 框架改 IDEX
max_velocity: 300
max_accel: 10000
max_z_velocity: 15
max_z_accel: 350
square_corner_velocity: 10.0
```

- X：`-50 → 300`（`stepper_x` + `dual_carriage`）
- Y：`-1 → 250`（`stepper_y` + `stepper_y1`，双 Y 电机）
- Z：`-4 → 250`，三 Z（`stepper_z` / `z1` / `z2`）；**2026-12-16 起 `stepper_z.endstop_pin: ^PG10`（小球对刀器开关）**，`position_endstop = 1.100`（小球触发时喷嘴距床面，实测），`homing_speed 5 / second_homing_speed 2 / homing_retract_dist 2`

## 2. 步进驱动（全部 TMC2209 UART）

| 轴 | step_pin | uart_pin | run_current | microsteps | rotation_distance |
|---|---|---|---|---|---|
| `stepper_x` | PF9 | PF2 | 1.2 | 64 | 40 |
| `dual_carriage` | PF13 | PC4 | 1.2 | 64 | 40 |
| `stepper_y` | PG0 | PD11 | 1.2 | 64 | 40 |
| `stepper_y1` | PG4 | PC7 | 1.2 | 64 | 40 |
| `stepper_z` | PF11 | PC6 | 1.0 | 64 | 8 |
| `stepper_z1` | PC13 | PE4 | 1.0 | 64 | 8 |
| `stepper_z2` | PE2 | PE1 | 1.0 | 64 | 8 |
| `extruder`（左） | EBBCanL:gpio18 | EBBCanL:gpio20 | 0.6 | 32 | 36.49928 |
| `extruder1`（右） | EBBCanR:PD0 | EBBCanR:PA15 | 1.4 | 32 | 6.4 |

X 轴限位：`EBBCanL:gpio24`；右头（dual_carriage）限位：`EBBCanR:PB6`；Y 限位：`PG6`、`PG9`。

> `rotation_distance: 6.4` 的右侧挤出机与左侧 36.49928 差异极大，说明两头挤出机型号/减速比不同，**恢复时必须原样照搬，不要"统一"**。

## 3. 热端与热床

| 项 | 左 `extruder` | 右 `extruder1` |
|---|---|---|
| heater_pin | `EBBCanL:gpio7` | `EBBCanR:PB13` |
| sensor_pin / type | `EBBCanL:gpio27` / Generic 3950 | `EBBCanR:PA3` / Generic 3950 |
| nozzle_diameter | 0.40 | 0.40 |
| pressure_advance | 0.035 (smooth 0.040) | 0.035 (smooth 0.040) |

热床：`heater_pin: PA1`，`sensor_pin: PF3`，Generic 3950，`max_temp: 120`。

## 4. 探针 / 调平

- **Cartographer**（CAN 探针，`canbus_uuid: 92678e629fa8`）：`x_offset: 0`，`y_offset: 22.5`，`calibration_method: touch`；`scanner` 段为注释状态。
- `[z_tilt]`（**已改过的非标准值，勿套用原厂 Trident 配置**）：
  - `z_positions`: `(-85, 18)`, `(125, 318)`, `(335, 18)`
  - `points`: `(35, 30)`, `(125, 185)`, `(215, 30)`
- `[screws_tilt_adjust]`（klicky 文件内）、`klicky-z-calibration.cfg`、`[bed_mesh]`

## 5. 加速度计（输入整形）

| 段 | cs_pin | SPI 引脚 | axes_map |
|---|---|---|---|
| `[adxl345]`（左） | EBBCanL:gpio1 | sclk gpio2 / mosi gpio0 / miso gpio3 | `z,-y,x` |
| `[adxl345 R]`（右） | EBBCanR:PB12 | sclk PB10 / mosi PB11 / miso PB2 | `x,-y,z` |

`[resonance_tester]` 探测点 `125,125,5`；`[input_shaper]` 已保存实测值（见 printer.cfg 587 行附近）。

## 6. 风扇 / 输出

| 段 | 引脚 | 备注 |
|---|---|---|
| `fan_generic XMfanL` | EBBCanL:gpio13 | 左模型风扇（可由宏调速） |
| `fan_generic XMfanR` | EBBCanR:PA0 | 右模型风扇 |
| `temperature_fan core_fan` | PD15 | 上位机（树莓派）散热，随 host 温度 |
| `heater_fan extruder_fan` | EBBCanL 侧 | 左热端散热，`fan_speed: 1.0` |
| `heater_fan extruder1_fan` | EBBCanR 侧 | 右热端散热 |
| `controller_fan 驱动散热` | PA8 | `max_power: 0.6` |
| `controller_fan 主板散热` | PD14 | `max_power: 0.6` |
| `output_pin led_light` | PA3 | 舱内照明 |

## 7. 温度传感器（监控）

`temperature_sensor 主板` (temperature_mcu)、`raspberry_pi` (temperature_host)、`EBBCanL` / `EBBCanR` / `cartographer`（各 MCU 温度）。

## 8. 宏清单（恢复后自查用）

- **IDEX / 双头**（`IDEX_mode.cfg`）：`DC_VARS`、`T0`、`T1`、`_SWAP_T0`、`_SWAP_T1`、`_PARK_TOOL`、`_NOZZLE_SCRUB`、`M605`、`ACTIVATE_PRIMARY_MODE`、`ACTIVATE_COPY_MODE`、`ACTIVATE_MIRROR_MODE`
- **对刀 / 偏移**（`nozzle_align.cfg`）：`CALIBRATE_TOOL_OFFSETS`、`BALL_APPROACH`、`BALL_GO`、`BALL_QUERY`、`APPLY_LAST_TOOL_OFFSET`、`_APPLY_LAST_RESULT`、`X_offset_increase01` 等一组微调宏、`save_offsets_to_disk`、`display_current_offsets`
- **小球 Z 归零 / 床距标定**（2026-12-16 新增）：`BALL_Z_CALIBRATE`（标定 `stepper_z.position_endstop`）、`_BALL_CENTER_SAVE`（`TOOL_LOCATE_SENSOR` 球心写回 `_BALL.x/y` 并存 `idex-variables.cfg` 的 `ball_x/ball_y`）、`delayed_gcode _load_ball_center`（开机 3.5s 恢复球心）；`homing_override` 的 Z 归零 = T0 150°C + `_NOZZLE_WIPE` + 两次压球 `G28 Z0`
- **打印流程**：`START_PRINT`（含 `Z_TILT_ADJUST` 后 `G28 Z0` 复压小球）、`END_PRINT`、`_ON_LAYER_CHANGE`、`TIMELAPSE_TAKE_FRAME`（`ktamv-macros.cfg`）
- **KTAMV 摄像头找喷嘴中心**：`CALIB_CAMERA_KTAMV`、`FIND_NOZZLE_CENTER_KTAMV`、`SET_ORIGIN_KTAMV`、`GET_OFFSET_KTAMV`、`PRINT_OFFSET_KTAMV`、`START_PREVIEW_KTAMV`
- **灯光**（`SB_leds.cfg` / `led_effect.cfg`）：16 + 1 个灯效宏
- **其他**：`G32`（printer.cfg 内自定义）、`M106/M107`、`_SET_PRINT_FANS_SPEED`、`PID_CALIBRATE`、`Z_TILT_ADJUST`、`BED_MESH_CALIBRATE` 的覆盖版本
- **Orca 兼容层**（`orca_compat.cfg`）：4 个宏，供切片软件调用
- **KlipperScreen**（`KlipperScreen.conf`）：更多设置 面板内挂 `小球对刀`、`对刀定位预览`、`对刀探针状态`、**`小球-床距标定`（`panel: zcalibrate`，2026-12-16 起替代原 Z 偏移校准）**、`关闭电机`；语言 `zh_CN`；`[graph Printer]` 隐藏 `temperature_fan core_fan`、`extruder`
- **KlipperScreen 本地源码改动**（`plugins/KlipperScreen/`）：`panels/zcalibrate.py`（重写）、`screen.py`、`panels/job_status.py`，恢复时必须覆盖到 `~/KlipperScreen/`

## 9. MCU

| MCU | 连接方式 | 标识 | 备注 |
|---|---|---|---|
| 主板 | USB | `/dev/serial/by-id/usb-Klipper_stm32f446xx_22004D000451313133353932-if00` | Octopus 类（stm32f446，引脚 PA/PB/PC/PD/PE/PF/PG 全用） |
| EBBCanL | CAN | `85c892cb6f52` | 左工具头 |
| EBBCanR | CAN | `c6f1a775000c` | 右工具头 |
| cartographer | CAN | `92678e629fa8` | 探针 |

CAN 适配器：USB gs_usb（CANable / Geschwister Schneider），`bitrate 1000000`，`txqueuelen 1024`，由 `system/can0-setup.service` 在 `network-pre.target` 后、`klipper.service` 前执行。
