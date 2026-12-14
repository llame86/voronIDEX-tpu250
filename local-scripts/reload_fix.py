import json, time, re, urllib.request, urllib.parse

BASE = 'http://127.0.0.1'

def get(p, t=30):
    with urllib.request.urlopen(BASE + p, timeout=t) as r:
        return json.loads(r.read().decode())

def post(p, t=120):
    req = urllib.request.Request(BASE + p, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=t) as r:
            return r.read().decode()[:300]
    except Exception as ex:
        return 'ERR %s' % ex

def script(s, t=120):
    return post('/printer/gcode/script?script=' + urllib.parse.quote(s), t)

def info():
    return get('/printer/info')['result']

def origin():
    s = get('/printer/objects/query?gcode_move&toolhead')['result']['status']
    return s['gcode_move']['homing_origin'], s['toolhead']['position'], s['toolhead']['homed_axes']

print('before restart origin =', origin()[0], flush=True)
print('restart:', post('/printer/restart', 60), flush=True)

# 等 klippy ready
for i in range(60):
    time.sleep(3)
    st = info()['state']
    if st == 'ready':
        print('klippy ready after %ds' % (i*3), flush=True)
        break
else:
    print('NOT READY, state=', info(), flush=True)
    raise SystemExit(1)

time.sleep(2)
print('after restart origin =', origin(), flush=True)

print('G28:', script('G28', 240), flush=True)
time.sleep(2)
print('after G28 origin =', origin(), flush=True)

# 恢复 Z 基准 0.1（绝对赋值，幂等）
print('Z base ->', script('SET_GCODE_OFFSET Z=0.1'), flush=True)
time.sleep(1)
print('origin now =', origin()[0], flush=True)

# 把 DC_VARS 三个偏移清零（让 drift 检查不误判，本机将从零重新标定）
for k in ('offset_x', 'offset_y', 'offset_z'):
    script('SET_GCODE_VARIABLE MACRO=DC_VARS VARIABLE=%s VALUE=0.0' % k)
d = get('/printer/objects/query?gcode_macro%20DC_VARS')['result']['status'].get('gcode_macro DC_VARS', {})
print('DC_VARS =', {k: d.get(k) for k in ('offset_x', 'offset_y', 'offset_z')}, flush=True)
print('macro 存在性:', 'CALIBRATE_TOOL_OFFSETS ok' if 'CALIBRATE_TOOL_OFFSETS' in
      json.dumps(get('/printer/gcode/help')['result'], ensure_ascii=False)[:999999] else 'MISSING', flush=True)
