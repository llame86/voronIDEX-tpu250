import json, time, urllib.request, urllib.parse

BASE = 'http://127.0.0.1'

def q(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return json.loads(r.read().decode())

def script(s, timeout=60):
    url = BASE + '/printer/gcode/script?script=' + urllib.parse.quote(s)
    req = urllib.request.Request(url, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode())
        return str(d.get('result', '')).strip().replace('\n', ' | ')
    except Exception as ex:
        return 'ERR %s' % ex

def state():
    d = q('/printer/objects/query?gcode_move&toolhead')
    s = d['result']['status']
    return s['gcode_move']['homing_origin'], s['toolhead']['position'], s['toolhead']['extruder']

def probe_state():
    r = script('TOOL_CALIBRATE_QUERY_PROBE', 30)
    return 'TRIGGERED' if 'TRIGGERED' in r else ('open' if 'open' in r else r)

ho, pos, ext = state()
print('now: origin=%s pos=%s ext=%s' % (ho, [round(v,3) for v in pos], ext), flush=True)
print('sensor now: %s' % probe_state(), flush=True)

print(script('M104 S0 T0'), flush=True)
print(script('M104 S0 T1'), flush=True)

# 归零，确保坐标一致
print('G28:', script('G28', 300), flush=True)
print(script('BED_MESH_CLEAR'), flush=True)

def approach(tool, seq_name):
    print('===== %s =====' % seq_name, flush=True)
    r = script(tool, 120)
    print(tool, r, flush=True)
    ho, pos, ext = state()
    print('  origin=%s extruder=%s' % ([round(v,3) for v in ho], ext), flush=True)
    # 移到小球正上方（回零坐标），先高 Z
    script('G0 Z40 F3000', 60)
    script('G0 X144.5 Y238.0 F9000', 60)
    ho, pos, ext = state()
    print('  after XY move: machine pos=%s' % ([round(v,3) for v in pos],), flush=True)
    print('  sensor at Z40: %s' % probe_state(), flush=True)
    for z in (10, 7, 6, 5, 4.6, 4.2, 3.8, 3.5, 3.2):
        script('G0 Z%.2f F1200' % z, 60)
        ho, pos, ext = state()
        print('  cmdZ=%-5.2f machineZ=%-7.3f sensor=%s' % (z, pos[2], probe_state()), flush=True)
    script('G0 Z40 F3000', 60)

approach('T0', 'T0 从上往下探小球')
approach('T1', 'T1 从上往下探小球（偏移已生效）')

print('--- restore ---', flush=True)
print(script('T0', 120), flush=True)
script('G0 Z40 F3000', 60)
