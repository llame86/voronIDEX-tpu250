#!/usr/bin/env bash
# voronIDEX-tpu250 —— 半自动恢复脚本
# 默认 dry-run，只打印将要执行的动作；加 --apply 才真正写文件。
# 用法：  sudo ./restore.sh            # 预演
#        sudo ./restore.sh --apply    # 执行
#        sudo ./restore.sh --apply --with-systemd   # 同时安装 systemd 单元与 nginx
set -euo pipefail

APPLY=0; WITH_SYSTEMD=0
for a in "$@"; do
  case "$a" in
    --apply) APPLY=1 ;;
    --with-systemd) WITH_SYSTEMD=1 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
  esac
done

REPO="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="${HOME:-/home/pi}"
CONFIG_DST="$HOME_DIR/printer_data/config"
EXTRAS_DST="$HOME_DIR/klipper/klippy/extras"

run() { if [ "$APPLY" = 1 ]; then echo "+ $*"; eval "$@"; else echo "[dry] $*"; fi; }

echo "== 仓库: $REPO"
echo "== 目标用户目录: $HOME_DIR   (apply=$APPLY systemd=$WITH_SYSTEMD)"

[ -d "$REPO/config" ] || { echo "!! 找不到 config/，请在仓库根目录运行"; exit 1; }

if [ ! -d "$HOME_DIR/printer_data" ]; then
  echo "!! $HOME_DIR/printer_data 不存在：先装好 Klipper/Moonraker 再运行本脚本"; exit 1
fi

echo "-- 1. 配置目录"
if [ -f "$CONFIG_DST/printer.cfg" ] && [ "$APPLY" = 1 ]; then
  run "mv '$CONFIG_DST' '${CONFIG_DST}.before-restore-$(date +%Y%m%d-%H%M%S)'"
fi
run "mkdir -p '$CONFIG_DST'"
run "cp -a '$REPO/config/.' '$CONFIG_DST/'"
run "chown -R \$(id -un):\$(id -gn) '$CONFIG_DST'"

echo "-- 2. 自定义 Klipper 模块"
run "mkdir -p '$EXTRAS_DST'"
run "cp -a '$REPO/plugins/klipper/klippy/extras/.' '$EXTRAS_DST/'"
if [ -d "$HOME_DIR/klipper_z_calibration" ]; then
  run "ln -sf '$HOME_DIR/klipper_z_calibration/z_calibration.py' '$EXTRAS_DST/z_calibration.py'"
else
  echo "   ! 未发现 ~/klipper_z_calibration，z_calibration.py 将以普通文件形式留在 extras/（功能可用）"
fi

echo "-- 3. 服务环境变量"
run "cp -a '$REPO/systemd/printer_data/.' '$HOME_DIR/printer_data/'"

if [ "$WITH_SYSTEMD" = 1 ]; then
  echo "-- 4. systemd 单元（需要 root）"
  [ "$(id -u)" = 0 ] || { echo "!! --with-systemd 需要 root"; exit 1; }
  run "install -m 644 '$REPO/systemd/klipper.service' '$REPO/systemd/moonraker.service' '$REPO/systemd/KlipperScreen.service' /etc/systemd/system/"
  run "install -m 644 '$REPO/system/can0-setup.service' /etc/systemd/system/"
  run "systemctl daemon-reload"
  run "systemctl enable can0-setup klipper moonraker KlipperScreen"
  echo "-- 5. nginx（Fluidd）"
  run "install -m 644 '$REPO/system/nginx-fluidd' /etc/nginx/sites-available/fluidd"
  run "ln -sf /etc/nginx/sites-available/fluidd /etc/nginx/sites-enabled/fluidd"
  run "nginx -t && systemctl reload nginx"
else
  echo "-- 4~5. 跳过 systemd / nginx（加 --with-systemd 启用）"
fi

cat <<'EOF'

== 收尾提示
1) 换过主板/工具头 => 必须改 printer.cfg：
     ls -l /dev/serial/by-id/*                       # 主板 serial
     ~/klippy-env/bin/python ~/klipper/lib/canboot/flash_can.py -q   # CAN UUID
2) python 依赖对照 docs/pip-freeze-*.txt，Cartographer 需：
     ~/klippy-env/bin/pip install cartographer3d-plugin==1.9.0
3) 重启服务后看日志：journalctl -u klipper -n 80 / tail -50 ~/printer_data/logs/klippy.log
4) 校准顺序见 docs/RESTORE.md 步骤 9。
EOF
