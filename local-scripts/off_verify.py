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
        return None

def store(n=100):
    try:
        return get('/server/gcode_store?count=%d' % n)['result']['gcode_store']
    except Exception:
        return []

def _collect(t0, seen):
    for m in store(120):
        if m['time'] > t0 and all(m['message'] != x for x in seen):
            seen.append(m['message'])
    return seen

def run(s, wait_pattern=None, hard_timeout=60):
    """执行 gcode，返回本次产生的响应文本。
    wait_pattern 给定时，即使 HTTP 超时也继续轮询消息直到匹配/超时。"""
    s_last = store(1)
    t0 = s_last[-1]['time'] if s_last else 0
    seen = []
    res = post_script(s, timeout=hard_timeout)
    if res is not None and wait_pattern is None:
        _collect(t0, seen)
        return '\n'.join(seen)
    # 需要等长命令完成：轮询
    deadline = time.time() + (420 if wait_pattern else 30)
    pat = re.compile(wait_pattern) if wait_pattern else None
    while time.time() < deadline:
        start = time.time()
        time.sleep(2)
        _collect(t0, seen)
        txt = '\n'.join(seen)
        if pat and pat.search(txt):
            time.sleep(2)
            _collect(t0, seen)
            break
        if re.search(r'!!|Move out of range|triggered prior|Internal error|shutdown', txt):
            time.sleep(1)
            _collect(t0, seen)
            break
        if res is not None and time.time() - start > 4:
            # 命令早已返回且没有新消息 -> 结束
            if not _collect(t0, seen):
                break
    return '\n'.join(seen)

def pos():
    s = get('/printer/objects/query?gcode_move&toolhead')['result']['status']
    return s['gcode_move']['homing_origin'], s['toolhead']['position'], s['toolhead']['extruder']

def clean(txt, pat=None):
    noise = ('G0', 'G1', 'G28', 'G90', 'G91', 'M104', 'M109', 'BED_MESH_CLEAR',
             '_BALL', 'TOOL_CALIBRATE', 'SET_GCODE_', 'SAVE_OFFSETS', 'RESPOND')
    out = []
    for l in txt.split('\n'):
        if not l.strip():
            continue
        if l.startswith(noise):
            continue
        out.append(l)
    return ' | '.join(out)

ho, p, ext = pos()
print('起始: origin=%s pos=%s ext=%s' % ([round(v,3) for v in ho], [round(v,3) for v in p], ext), flush=True)

print('\n===== A. T0 定球心 =====', flush=True)
print('T0:', clean(run('T0', hard_timeout=120)), flush=True)
print('XY清零:', clean(run('SET_GCODE_OFFSET X=0 Y=0')), flush=True)
print('定位:', clean(run('_BALL_MOVE_ABOVE', hard_timeout=120)), flush=True)
r = run('TOOL_LOCATE_SENSOR', wait_pattern=r'Sensor location at|!!|Move out of range')
print('LOCATE:', clean(r), flush=True)
m = re.search(r'Sensor location at ([\d.,-]+)', r)
S0 = [float(x) for x in m.group(1).split(',')] if m else None
print('S0 =', S0, flush=True)

print('\n===== B. T1（当前偏移）残留测量 =====', flush=True)
print('T1:', clean(run('T1', hard_timeout=120)), flush=True)
ho, p, ext = pos()
print('T1 生效偏移 =', [round(v,3) for v in ho], ' ext =', ext, flush=True)
print('定位:', clean(run('_BALL_MOVE_ABOVE', hard_timeout=120)), flush=True)
r = run('TOOL_CALIBRATE_TOOL_OFFSET', wait_pattern=r'Tool offset is|!!|Move out of range')
print('MEASURE:', clean(r), flush=True)
m = re.search(r'Tool offset is ([\d.,-]+)', r)
Rb = [float(x) for x in m.group(1).split(',')] if m else None
print('>>> 当前偏移下的残留 =', Rb, flush=True)

print('\n===== 收尾 =====', flush=True)
print('T0:', clean(run('T0', hard_timeout=120)), flush=True)
run('G0 Z40 F3000')
ho, p, ext = pos()
print('最终: origin=%s pos=%s' % ([round(v,3) for v in ho], [round(v,3) for v in p]), flush=True)
