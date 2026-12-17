# plugins/KlipperScreen — 原机对 KlipperScreen 的本地修改

基准版本：KlipperScreen **`f2eb6919c0fcbcd4bab91ba59a5708415963d2ac`**（2026-10-02）
这些改动在原机上是 **working tree 修改、未 commit**（`git status` 显示 `M`）。

## 文件

| 路径 | 说明 |
|---|---|
| `screen.py` | 改过；覆盖到 `~/KlipperScreen/screen.py` |
| `panels/job_status.py` | 改过；覆盖到 `~/KlipperScreen/panels/job_status.py` |
| `panels/zcalibrate.py` | 重写为“小球-床面距离标定”面板；覆盖到 `~/KlipperScreen/panels/zcalibrate.py` |
| `klipperscreen-f2eb6919-changes.patch` | 对上述 3 个文件的完整 `git diff`（针对 f2eb6919） |

## 改动要点（2026-12-16 小球 Z 归零配套）

- `panels/zcalibrate.py`：标题“小球-床面距离标定”，点“开始标定”发 `BALL_Z_CALIBRATE`；提供 TESTZ 的 Z 上/下按钮把喷嘴降到刚好接触床面，点“接受”后调用 `Z_ENDSTOP_CALIBRATE` 并弹窗确认 `SAVE_CONFIG`。
- `screen.py`：面板路由/交互适配（`zcalibrate` 面板入口等）。
- `panels/job_status.py`：Z offset 显示与保存逻辑微调。

## 还原方法（二选一）

**方式 A：直接覆盖（简单）**

```bash
cp -a plugins/KlipperScreen/screen.py            ~/KlipperScreen/screen.py
cp -a plugins/KlipperScreen/panels/job_status.py ~/KlipperScreen/panels/job_status.py
cp -a plugins/KlipperScreen/panels/zcalibrate.py ~/KlipperScreen/panels/zcalibrate.py
sudo systemctl restart KlipperScreen   # 仅在新设备恢复时执行
```

**方式 B：打补丁（基于锁定版本）**

```bash
cd ~/KlipperScreen
git checkout f2eb6919c0fcbcd4bab91ba59a5708415963d2ac
git apply /path/to/voronIDEX-tpu250/plugins/KlipperScreen/klipperscreen-f2eb6919-changes.patch
```

## 备注

- 原机 `panels/AFC.py` 是失效软链（`/home/peng/...` 不存在），与本目录无关，未纳入。
- 原机还留有 `*.bak-20261216-*` 备份文件在 `~/KlipperScreen/`（未入库，也无需要）。
