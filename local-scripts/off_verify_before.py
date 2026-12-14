import json, time, re, urllib.request, urllib.parse

BASE = 'http://127.0.0.1'

def get(path, timeout=30):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return json.loads(r.read().decode())

def post_script(s, timeout=3):
    url = BASE + '/printer/gcode/script?script=' + urllib.parse.quote(s)
    req = urllib.request.Request(url, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode()
    except Exception:
        return None   # 客户端超时=命令仍在 klippy 里跑

def store(n=80):
    try:
        d = get('/server/gcode_store?count=%d' % n)
        return d['result']['gcode_store']
    except Exception:
        return []

def fire(s):
    """发送命令并等待其完成（通过消息缓冲判断）"""
    before = store(1)
    t0 = before[-1]['time'] if before else 0
    post_script(s, 3)
    deadline = time.time() + 420
    seen = []
    while time.time() < deadline:
        time.sleep(2)
        new = [m for m in store(60) if m['time'] > t0]
        for m in new:
            if m['time'] > t0 and m['message'] not in [x[0] for x in seen]:
                seen.append((m['message'], m['time']))
        txt = '\n'.join(m for m, _ in seen)
        if re.search(r'Sensor location at|Tool offset is|!!|Error|error|Move out of range|triggered', txt):
            # 再等 3 秒收尾
            time.sleep(3)
            new2 = [m for m in store(60) if m['time'] > t0]
            for m in new2:
                if m['message'] not in [x[0] for x in seen]:
                    seen.append((m['message'], m['time']))
            break
        # 命令已回到 idle 且至少收到一条响应
        st = get('/printer/objects/query?toolhead')['result']['status']
    return '\n'.join(m for m, _ in seen)

def pos():
    d = get('/printer/objects/query?gcode_move&toolhead')
    s = d['result']['status']
    return s['gcode_move']['homing_origin'], s['toolhead']['position'], s['toolhead']['extruder']

def clean(txt):
    keep = [l for l in txt.split('\n')
            if not l.startswith(('G0', 'G1', 'G28', 'G90', 'G91', 'M104', 'M109', 'T0', 'T1',
                                 'SET_GCODE_OFFSET', 'BED_MESH_CLEAR', '_BALL', 'TOOL_',
                                 'SET_GCODE_VARIABLE', 'SAVE_OFFSETS'))]
    return '\n'.join(keep)

print('======== 起始状态 ========')
ho, p, ext = pos()
print('origin=%s  pos=%s  ext=%s' % ([round(v, 3) for v in ho], [round(v, 3) for v in p], ext), flush=True)

print('\n======== A. T0 基准：定球心 ========', flush=True)
print(clean(fire('T0')), flush=True)
fire('SET_GCODE_OFFSET X=0 Y=0')
print(clean(fire('_BALL_MOVE_ABOVE')), flush=True)
r = fire('TOOL_LOCATE_SENSOR')
print(clean(r), flush=True)
m = re.search(r'Sensor location at ([\d.,-]+)', r)
S0 = [float(x) for x in m.group(1).split(',')] if m else None
print('S0 =', S0, flush=True)

print('\n======== B. T1 用【当前】偏移量测残留 ========', flush=True)
print(clean(fire('T1')), flush=True)
ho, p, ext = pos()
print('T1 生效偏移 =', [round(v, 3) for v in ho], flush=True)
print(clean(fire('_BALL_MOVE_ABOVE')), flush=True)
r = fire('TOOL_CALIBRATE_TOOL_OFFSET')
print(clean(r), flush=True)
m = re.search(r'Tool offset is ([\d.,-]+)', r)
Rb = [float(x) for x in m.group(1).split(',')] if m else None
print('残留(当前偏移) =', Rb, flush=True)

print('\n======== 收尾 ========', flush=True)
print(clean(fire('T0')), flush=True)
fire('G0 Z40 F3000')
ho, p, ext = pos()
print('origin=%s pos=%s' % ([round(v, 3) for v in ho], [round(v, 3) for v in p]), flush=True)
