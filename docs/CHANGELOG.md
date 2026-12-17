# 更新日志（CHANGELOG）

## 2026-12-17（最近更新）— 更新了小球 Z 归零

> 打印机侧改动实际发生在 2026-12-15 ~ 12-17；2026-12-17 拉取并作为新版本提交（不覆盖、不删除 2026-12-14 首次上传的内容，历史保留）。

### 一句话概括

**Z 轴归零从“虚拟探针（Cartographer）”改成“小球对刀器实体开关 `^PG10`”**，并配套重写了归零流程、新增小球-床距标定宏与 KlipperScreen 标定面板；同时顺手改了清嘴位置、打印前复压小球、重新对刀。

### 逐文件改动

#### `config/printer.cfg`
- `[stepper_z]`
  - `endstop_pin: probe:z_virtual_endstop` → **`endstop_pin: ^PG10`**（小球开关，与 `[tools_calibrate]` 共用，已 `allow_multi_use_pin`）
  - `position_endstop` 含义变为“小球触发时喷嘴距床面”，当前实测保存值 **`1.100`**（`#*# [stepper_z] position_endstop = 1.100`，由 `Z_ENDSTOP_CALIBRATE` 写入；注释里还留着冷态估算 0.600 的痕迹）
  - `homing_speed: 10 → 5`，`second_homing_speed: 3 → 2`，`homing_retract_dist: 0 → 2`
- `homing_override`
  - 新增安全兜底：整轴 G28 / Z 未归零且 XY 未归零时先 `SET_KINEMATIC_POSITION Z=0` + `G1 Z10` 降床；单独 `G28 Z0` 会先补归零 X/Y
  - Z 归零点改为小球：`M109 S150 T0` 加热 → `G28 Z0` 第一次压球 → `G0 Z10` → `_NOZZLE_WIPE` → 回到球心 `G28 Z0` 第二次压球
  - 压球前清 `SET_GCODE_OFFSET X=0 Y=0`，并用 `_BALL.x / _BALL.y`（持久化后的真实球心）
- `PURGE_TOOL`：划线位置改到热床外 —— T0 `X=-10`、T1 `X=260`（原为床内 `X5` / 计算值）
- `#*# [cartographer]`：`z_offset -0.337 → -1.037`；新增 `[cartographer coil] calibration` 段；`[cartographer scan_model default]` 系数更新
- 末尾 `#*#` 段：`[stepper_z] position_endstop = 1.100`

#### `config/nozzle_align.cfg`
- `_BALL.z: 4.0 → 1.0`（对刀器整体下降 3mm；X=144.5 / Y=238 为粗坐标，实际用精调值）
- 新增 `_BALL_CENTER_SAVE`：把 `TOOL_LOCATE_SENSOR` 找到的球心写回 `_BALL.x/y` 并 `SAVE_VARIABLE ball_x/ball_y`（带 ±12mm / ±3mm 校验）
- 新增 `delayed_gcode _load_ball_center`（`initial_duration: 3.5`）：开机自动恢复 `ball_x/ball_y` 到 `_BALL`
- 新增 **`BALL_Z_CALIBRATE`**：T0 → 清偏移 → `G28` → `Z_TILT_ADJUST` → 抬到球顶+15 → `G28 X0 Y0` → `TOOL_LOCATE_SENSOR` 四向找球心 → `_BALL_CENTER_SAVE` → `G28 Z0` 在真实球心复压 → 移到 `bed_mesh.zero_reference_position`（默认 125,125）→ 降到 `Z=position_endstop` → `Z_ENDSTOP_CALIBRATE` 手动对零

#### `config/idex-variables.cfg`
- 新增 `ball_x = 144.939`、`ball_y = 239.361`
- `t1_offset_x/y/z`：`-1.272 / 1.206 / 0.163` → `-1.259 / 1.256 / 0.127`

#### `config/orca_compat.cfg`
- `START_PRINT`：`Z_TILT_ADJUST` 之后新增 `G28 Z0`（调平后小球复压，重新建立 Z=0）

#### `config/KlipperScreen.conf`
- 新增菜单：`[menu __main more zoffset]` → 名称 **“小球-床距标定”**，`panel: zcalibrate`（覆盖原 Z 偏移校准入口）
- `[graph Printer]` 隐藏 `extruder`

#### `plugins/KlipperScreen/`（原机 `~/KlipperScreen` 未提交的本地修改，已纳入备份）
- `panels/zcalibrate.py`：**重写**为“小球-床面距离标定”面板（发送 `BALL_Z_CALIBRATE`，TESTZ 手动对零、接受后 `Z_ENDSTOP_CALIBRATE` + 确认 `SAVE_CONFIG`）
- `screen.py`、`panels/job_status.py`：配套改动（+9 / +10 行量级）
- 同时导出 `klipperscreen-f2eb6919-changes.patch`（相对锁定 commit `f2eb6919` 的完整 diff）

#### 新增的备份/快照文件（`config/` 内）
- `printer-20261215_165045.cfg`、`printer-20261216_090650.cfg`、`printer-20261216_151526.cfg`、`printer-20261216_160011.cfg`
- 一系列 `*.bak-20261215-* / *.bak-20261216-*`（ballz、ballcenter、xyhome、zoffset-purge、purge-5mm、bedmax、before-save、before-touch 等）

#### `local-scripts/cartographer_calib_20261215/`
- 新增 Cartographer 温度标定数据：`cartographer_temp_calib_h1mm_20261215_155219.csv`、`h2mm_20261215_162111.csv`、`h3mm_20261215_164859.csv`

### 恢复时要注意
- 若只恢复到旧版（12-14）配置，Z 归零会走 Cartographer 虚拟探针，**与当前硬件/预期不一致**；请用本版全部文件。
- `position_endstop = 1.100` 是这台机器当前实测值，换喷嘴/换床/动对刀器后要重跑一次“小球-床距标定”。
- KlipperScreen 三个文件要覆盖到 `~/KlipperScreen/`（见 `plugins/KlipperScreen/README.md`），否则新面板打不开。

---

## 2026-12-14 — 首次全量备份

初始快照（提交 `62a79946`）：`printer_data/config` 全量、15 个自定义 `klippy/extras` 模块、`klipper_z_calibration`、systemd/nginx/boot 配置、`docs/` 与 `restore.sh`，版本锁定 Klipper `461c4e37` / Moonraker `9e676eb` / KlipperScreen `f2eb6919`。
