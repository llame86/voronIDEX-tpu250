import json, time, urllib.request, urllib.parse

BASE = 'http://127.0.0.1'

def q(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return json.loads(r.read().decode())

def script(s, timeout=300):
    url = BASE + '/printer/gcode/script?script=' + urllib.parse.quote(s)
    req = urllib.request.Request(url, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode())
        return d.get('result', '')
    except Exception as ex:
        return 'ERROR: %s' % ex

def st():
    d = q('/printer/objects/query?gcode_move&toolhead&extruder&extruder1')
    s = d['result']['status']
    return s['gcode_move']['homing_origin'], s['toolhead']['position'], s['toolhead']['extruder'], s['extruder1']['temperature']

# 等 extruder1 降到 45 度以下，避免冷料挂珠造成假触发
for i in range(60):
    _, _, _, t1 = st()
    if t1 < 45:
        break
    time.sleep(5)
print('extruder1 temp before test: %.1f' % t1, flush=True)

script('M104 S0 T0')
script('M104 S0 T1')

print('--- G28 ---', flush=True)
print(script('G28', 300), flush=True)
print(script('BED_MESH_CLEAR'), flush=True)

# 1) T0 基准：XY 偏移清零，记球心
print('--- T0 baseline ---', flush=True)
print(script('T0', 120), flush=True)
print(script('SET_GCODE_OFFSET X=0 Y=0'), flush=True)
print('homing_origin after T0/X0: %s' % (st()[0],), flush=True)
print(script('_BALL_MOVE_ABOVE', 120), flush=True)
r1 = script('TOOL_LOCATE_SENSOR', 400)
print(r1, flush=True)

# 2) 切 T1，保持偏移生效（关键：不清零！）
print('--- T1 with offsets ACTIVE ---', flush=True)
print(script('T1', 120), flush=True)
ho, pos, ext, _ = st()
print('homing_origin after T1: %s   extruder=%s' % (ho, ext), flush=True)
print(script('_BALL_MOVE_ABOVE', 120), flush=True)
r2 = script('TOOL_CALIBRATE_TOOL_OFFSET', 400)
print(r2, flush=True)

# 3) 附加：同样条件下再测一次 T1（重复性）
print('--- T1 second pass ---', flush=True)
r3 = script('TOOL_CALIBRATE_TOOL_OFFSET', 400)
print(r3, flush=True)

print('--- restore T0 ---', flush=True)
print(script('T0', 120), flush=True)
print('final homing_origin: %s' % (st()[0],), flush=True)
