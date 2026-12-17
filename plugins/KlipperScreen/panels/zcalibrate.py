# 小球-床面距离标定面板（重写自 KlipperScreen panels/zcalibrate.py）
#
# 背景：2026-12-16 起 stepper_z endstop_pin = ^PG10（小球对刀器实体开关），
#       Klipper 的 stepper_z position_endstop 就是“小球触发时喷嘴距床面的距离”。
#
# 本面板替代原 Z Calibrate 面板：
#   开始标定 -> 发送 BALL_Z_CALIBRATE（T0 加热 150°C + 清嘴 + 小球两次压球归零
#               + 涡流调平 + 复压球 + 移到床面参考点 + 进入 Z_ENDSTOP_CALIBRATE）
#   用户用 Z 上/下按钮（TESTZ）把喷嘴降到刚好接触床面，点“接受”
#   Klipper 计算新的 stepper_z position_endstop，弹窗确认 SAVE_CONFIG 后重启生效。
import logging
import time

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango

from ks_includes.screen_panel import ScreenPanel


class Panel(ScreenPanel):
    distances = ["0.01", "0.02", "0.05", "0.1", "0.25"]
    distance = "0.05"

    def __init__(self, screen, title):
        title = title or "小球-床面距离标定"
        super().__init__(screen, title)
        self.widgets = {}
        self.busy = False
        self.busy_since = 0.0
        self.mp_active = False
        self.mp_z = None
        self.accepted_pending = False
        self.saved_p = self._read_saved_p()
        self.setup_ui()
        self.activate()

    def _read_saved_p(self):
        try:
            section = self._printer.get_config_section("stepper_z")
            if not section:
                return None
            val = section.get("position_endstop")
            return float(val) if val is not None else None
        except Exception:
            logging.exception("zcalibrate: cannot read stepper_z position_endstop")
            return None

    def setup_ui(self):
        pos = Gtk.Grid(column_homogeneous=True, row_homogeneous=True)
        self.widgets["saved"] = Gtk.Label(label="--")
        self.widgets["current"] = Gtk.Label(label="Z: ?")
        self.widgets["new"] = Gtk.Label(label="--")
        rows = [
            ("已保存小球-床距", self.widgets["saved"]),
            ("当前 Z 位置", self.widgets["current"]),
            ("接触后新床距", self.widgets["new"]),
        ]
        for r, (name, w) in enumerate(rows):
            lbl = Gtk.Label(label=name)
            lbl.set_halign(Gtk.Align.START)
            lbl.set_hexpand(True)
            w.set_halign(Gtk.Align.END)
            w.set_ellipsize(Pango.EllipsizeMode.END)
            pos.attach(lbl, 0, r, 1, 1)
            pos.attach(w, 1, r, 1, 1)

        self.status = Gtk.Label(label="")
        self.status.set_line_wrap(True)
        self.status.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.status.set_justify(Gtk.Justification.CENTER)
        self.status.set_max_width_chars(44)

        self.buttons = {
            "start": self._gtk.Button("resume", "开始标定", "color3"),
            "zpos": self._gtk.Button("z-farther", "Z 上移", "color4"),
            "zneg": self._gtk.Button("z-closer", "Z 下移", "color1"),
            "complete": self._gtk.Button("complete", "接受", "color3"),
            "cancel": self._gtk.Button("cancel", "中止", "color2"),
        }
        self.buttons["start"].connect("clicked", self.ask_start)
        self.buttons["zpos"].connect("clicked", self.move, "+")
        self.buttons["zneg"].connect("clicked", self.move, "-")
        self.buttons["complete"].connect("clicked", self.accept)
        self.buttons["cancel"].connect("clicked", self.ask_abort)

        distgrid = Gtk.Grid()
        for j, i in enumerate(self.distances):
            self.widgets[f"dist{i}"] = self._gtk.Button(label=i)
            self.widgets[f"dist{i}"].set_direction(Gtk.TextDirection.LTR)
            self.widgets[f"dist{i}"].connect("clicked", self.change_distance, i)
            ctx = self.widgets[f"dist{i}"].get_style_context()
            ctx.add_class("horizontal_togglebuttons")
            if i == self.distance:
                ctx.add_class("horizontal_togglebuttons_active")
            distgrid.attach(self.widgets[f"dist{i}"], j, 0, 1, 1)
        self.widgets["move_dist"] = Gtk.Label(label="移动步距 (mm)")
        distances = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        distances.pack_start(self.widgets["move_dist"], True, True, 0)
        distances.pack_start(distgrid, True, True, 0)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        info.pack_start(pos, True, True, 0)
        info.pack_start(self.status, False, False, 0)

        grid = Gtk.Grid(column_homogeneous=True)
        if self._screen.vertical_mode:
            grid.attach(self.buttons["start"], 0, 0, 2, 1)
            grid.attach(info, 0, 1, 2, 1)
            grid.attach(self.buttons["zneg"], 0, 2, 1, 1)
            grid.attach(self.buttons["zpos"], 1, 2, 1, 1)
            grid.attach(self.buttons["complete"], 0, 3, 1, 1)
            grid.attach(self.buttons["cancel"], 1, 3, 1, 1)
            grid.attach(distances, 0, 4, 2, 1)
        else:
            grid.attach(self.buttons["start"], 0, 0, 2, 1)
            grid.attach(info, 2, 0, 2, 2)
            grid.attach(self.buttons["zneg"], 0, 1, 1, 1)
            grid.attach(self.buttons["zpos"], 1, 1, 1, 1)
            grid.attach(self.buttons["complete"], 0, 2, 1, 1)
            grid.attach(self.buttons["cancel"], 1, 2, 1, 1)
            grid.attach(distances, 2, 2, 2, 1)
        self.content.add(grid)

    def _set_status(self, text):
        self.status.set_text(text)

    def activate(self):
        self.saved_p = self._read_saved_p()
        self.widgets["saved"].set_text(
            f"{self.saved_p:.3f} mm" if self.saved_p is not None else "未配置"
        )
        self.mp_active = bool(self._printer.get_stat("manual_probe", "is_active"))
        self.mp_z = self._printer.get_stat("manual_probe", "z_position")
        if self.mp_active:
            self._buttons_calibrating()
            self._set_status("手动对零中：用 Z 下移让喷嘴刚好接触床面，然后点“接受”（勿压床）。")
        else:
            self._buttons_idle()
            if not self.busy:
                self._set_status(
                    "点“开始标定”：T0 加热 150°C 并清嘴，小球开关归零并调平，"
                    "最后停在床面参考点上方（约 0.5 mm）。"
                )
        self.update_preview()

    def _buttons_calibrating(self):
        self.buttons["start"].set_sensitive(False)
        for name in ("zpos", "zneg", "complete", "cancel"):
            self.buttons[name].set_sensitive(True)

    def _buttons_idle(self):
        self.buttons["start"].set_sensitive(not self.busy)
        for name in ("zpos", "zneg", "complete", "cancel"):
            self.buttons[name].set_sensitive(False)

    def ask_start(self, widget):
        if self.busy or self.mp_active:
            return
        label = Gtk.Label(
            label=(
                "开始标定小球-床面距离？\n\n"
                "将把 T0 加热到 150°C、清洗喷嘴，\n"
                "Z 轴在小球开关上归零、涡流探针调平后复压小球，\n"
                "再把喷嘴移到热床中心上方约 0.5 mm。\n"
                "过程中禁止用手触碰运动部件。"
            ),
            hexpand=True,
            vexpand=True,
            halign=Gtk.Align.CENTER,
            valign=Gtk.Align.CENTER,
            wrap=True,
            wrap_mode=Pango.WrapMode.WORD_CHAR,
        )
        buttons = [
            {"name": "开始", "response": Gtk.ResponseType.OK, "style": "dialog-info"},
            {"name": "取消", "response": Gtk.ResponseType.CANCEL, "style": "dialog-error"},
        ]
        self._gtk.Dialog("小球-床距标定", buttons, label, self._start_confirm)

    def _start_confirm(self, dialog, response_id):
        self._gtk.remove_dialog(dialog)
        if response_id != Gtk.ResponseType.OK:
            return
        self.busy = True
        self.busy_since = time.monotonic()
        self.buttons["start"].set_sensitive(False)
        self._set_status("准备中：150°C 清嘴 → 小球归零 → 调平 → 复压小球 → 到床面参考点…")
        self._screen._ws.api.gcode_script("BALL_Z_CALIBRATE")

    def ask_abort(self, widget):
        if not self.mp_active:
            return
        label = Gtk.Label(
            label="中止手动对零？\n喷嘴会抬起、T0 加热关闭。",
            hexpand=True,
            vexpand=True,
            halign=Gtk.Align.CENTER,
            valign=Gtk.Align.CENTER,
            wrap=True,
            wrap_mode=Pango.WrapMode.WORD_CHAR,
        )
        buttons = [
            {"name": "中止", "response": Gtk.ResponseType.OK, "style": "dialog-error"},
            {"name": "继续", "response": Gtk.ResponseType.CANCEL, "style": "dialog-info"},
        ]
        self._gtk.Dialog("中止标定", buttons, label, self._abort_confirm)

    def _abort_confirm(self, dialog, response_id):
        self._gtk.remove_dialog(dialog)
        if response_id != Gtk.ResponseType.OK:
            return
        self.busy = False
        self.buttons["start"].set_sensitive(True)
        self._set_status("已中止。")
        self._screen._ws.api.gcode_script("ABORT\nG0 Z10 F1200\nM104 S0 T0")

    def process_update(self, action, data):
        if action != "notify_status_update":
            return
        if "manual_probe" in data:
            mp = data["manual_probe"]
            was_active = self.mp_active
            if "is_active" in mp:
                self.mp_active = bool(mp["is_active"])
            if "z_position" in mp:
                self.mp_z = mp["z_position"]
            if self.mp_active:
                self.busy = False
                self._buttons_calibrating()
                if not was_active:
                    self._set_status(
                        "手动对零中：用 Z 下移让喷嘴刚好接触床面，然后点“接受”（勿压床）。"
                    )
            else:
                self._buttons_idle()
                if was_active:
                    if self.accepted_pending:
                        self._set_status(
                            "已接受：新小球-床距已算出，请在弹窗确认保存（SAVE_CONFIG）后重启生效。"
                        )
                        self.accepted_pending = False
                    else:
                        self._set_status("已退出手动对零。想重新标定请再点“开始标定”。")
        if "gcode_move" in data and "gcode_position" in data["gcode_move"]:
            self.widgets["current"].set_text(
                f"Z: {data['gcode_move']['gcode_position'][2]:.3f} mm"
            )
        if "idle_timeout" in data and not self.mp_active and self.busy:
            state = data["idle_timeout"].get("state")
            if state == "Ready" and (time.monotonic() - self.busy_since) > 2.0:
                self.busy = False
                self._buttons_idle()
                self._set_status("未进入手动对零，请查看报错信息后重试。")
        self.update_preview()

    def update_preview(self):
        if self.mp_active and self.saved_p is not None:
            z = self.mp_z
            if z is None:
                pos = self._printer.get_stat("gcode_move", "gcode_position")
                z = pos[2] if pos else None
            if z is not None:
                self.widgets["new"].set_text(f"{self.saved_p - float(z):.3f} mm")
                return
        self.widgets["new"].set_text("--")

    def change_distance(self, widget, distance):
        self.widgets[f"dist{self.distance}"].get_style_context().remove_class(
            "horizontal_togglebuttons_active"
        )
        self.distance = distance
        self.widgets[f"dist{distance}"].get_style_context().add_class(
            "horizontal_togglebuttons_active"
        )

    def move(self, widget, direction):
        if not self.mp_active:
            return
        self._screen._ws.api.gcode_script(f"TESTZ Z={direction}{self.distance}")

    def accept(self, widget):
        if not self.mp_active:
            return
        self.accepted_pending = True
        self._set_status("已接受，等待 Klipper 计算新床距…")
        self._screen._ws.api.gcode_script("ACCEPT")
