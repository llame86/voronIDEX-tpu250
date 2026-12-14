import json, time, re, urllib.request, urllib.parse, sys

BASE = 'http://127.0.0.1'

def get(p, t=30):
    with urllib.request.urlopen(BASE + p, timeout=t) as r:
        return json.loads(r.read().decode())

def script(s, t=3):
    url = BASE + '/printer/gcode/script?script=' + urllib.parse.quote(s)
    req = urllib.request.Request(url, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=t) as r:
            return r.read().decode()
    except Exception:
        return None

def store(n=200):
    try:
        return get('/server/gcode_store?count=%d' % n)['result']['gcode_store']
    except Exception:
        return []

mode = sys.argv[1] if len(sys.argv) > 1 else 'poll'

if mode == 'fire':
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'CALIBRATE_TOOL_OFFSETS'
    s = store(1)
    t0 = s[-1]['time'] if s else 0
    open('/home/pi/.cal_t0', 'w').write(repr(t0))
    script(cmd, 3)
    print('fired:', cmd, 't0=', t0)
    raise SystemExit(0)

t0 = float(open('/home/pi/.cal_t0').read())
dur = float(sys.argv[2]) if len(sys.argv) > 2 else 300
seen = []
deadline = time.time() + dur
done = False
while time.time() < deadline:
    time.sleep(3)
    for m in store(200):
        if m['time'] > t0 and m['message'] not in seen:
            seen.append(m['message'])
            if m['type'] == 'response' and not m['message'].startswith('// Probe made contact'):
                print('  %s' % m['message'], flush=True)
    txt = '\n'.join(seen)
    if '小球对刀结束' in txt or '!!' in txt or '重试' in txt and '不写入' in txt:
        done = True
        break
print('---- FINISHED' if done else '---- STILL RUNNING', flush=True)
print('contact 次数:', sum(1 for m in seen if 'Probe made contact' in m), flush=True)
for key in ('Sensor location at', 'Tool offset is', '换算偏移量', '已写入', '第 ', '实测 T1-T0'):
    for m in seen:
        if key in m and 'Probe made contact' not in m:
            pass
