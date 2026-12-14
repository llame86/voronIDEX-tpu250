import json, time, re, urllib.request, urllib.parse

BASE = 'http://127.0.0.1'

def get(p, t=30):
    with urllib.request.urlopen(BASE + p, timeout=t) as r:
        return json.loads(r.read().decode())

def post(p, t=90):
    req = urllib.request.Request(BASE + p, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=t) as r:
            return r.read().decode()
    except Exception as ex:
        return 'ERR %s' % ex

def script(s, t=90):
    return post('/printer/gcode/script?script=' + urllib.parse.quote(s), t)

def state():
    s = get('/printer/objects/query?gcode_move&toolhead')['result']['status']
    return s['gcode_move']['homing_origin'], s['toolhead']['position'], s['toolhead']['extruder']

def fmt(res):
    try:
        j = json.loads(res)
        r = j.get('result', '')
        return ('OK' if r == 'ok' else str(r)[:200])
    except Exception:
        return res[:200]

print('== 切换往返 ==', flush=True)
for name in ('T0', 'T1', 'T0', 'T1', 'T0'):
    r = script(name, 120)
    ho, p, ext = state()
    print('%-3s -> origin=%-28s ext=%-10s %s' % (
        name, [round(v, 3) for v in ho], ext, fmt(r)), flush=True)

print('\n== 擦嘴宏（T1 负偏移下）==', flush=True)
script('T1', 120)
print('T1 wipe:', fmt(script('_NOZZLE_WIPE SPAN=5 PASSES=1 Z=20', 120)), flush=True)
print('T0 wipe:', fmt(script('T0', 120) and script('_NOZZLE_WIPE SPAN=5 PASSES=1 Z=20', 120)), flush=True)
ho, p, ext = state()
print('after wipe: origin=%s pos=%s' % ([round(v,3) for v in ho], [round(v,3) for v in p]), flush=True)

print('\n== 服务/状态 ==', flush=True)
print('klippy:', get('/printer/info')['result']['state'], flush=True)
