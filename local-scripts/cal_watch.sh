#!/bin/bash
LOG=/home/pi/printer_data/logs/klippy.log
BASE=$(wc -l < "$LOG")
END=$((SECONDS+450))
while [ $SECONDS -lt $END ]; do
  T=$(curl -s "http://127.0.0.1/printer/objects/query?extruder&extruder1&toolhead" | python3 -c "
import sys,json
s=json.load(sys.stdin)['result']['status']
print('T0 %5.1f/%-4.0f T1 %5.1f/%-4.0f pos %s'%(s['extruder']['temperature'],s['extruder']['target'],s['extruder1']['temperature'],s['extruder1']['target'],[round(v,2) for v in s['toolhead']['position']]))")
  NEW=$(tail -n +$((BASE+1)) "$LOG" | grep -aE '^[^[:space:]]' | grep -aE 'Sensor location|Tool offset is|换算偏移量|实测 T1-T0|已写入|^第 |小球对刀结束|^!!|Probe samples|第 [0-9]/' | tail -8)
  echo "--- $(date +%H:%M:%S)  $T"
  [ -n "$NEW" ] && echo "$NEW"
  if tail -n +$((BASE+1)) "$LOG" | grep -aE '^[^[:space:]]' | grep -aqE '小球对刀结束|^!!'; then
     echo "=== DONE ==="; break
  fi
  sleep 10
done
