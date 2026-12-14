import json, time, re, urllib.request, urllib.parse
from off_verify import run, get, pos, clean, store

# 1) 先回 T0，保证 Z 基准不被打乱
print('T0:', clean(run('T0', hard_timeout=120)), flush=True)
ho, p, ext = pos()
print('T0 基准 Z =', ho[2], flush=True)

# 2) 写入"符号纠正后"的偏移：o = +d
NEW = dict(offset_x=-1.203, offset_y=1.223, offset_z=0.153)
for k, v in NEW.items():
    print('SET %s=%s ->' % (k, v), clean(run('SET_GCODE_VARIABLE MACRO=DC_VARS VARIABLE=%s VALUE=%s' % (k, v))), flush=True)

d = get('/printer/objects/query?gcode_macro%20DC_VARS')['result']['status']
dc = d.get('gcode_macro DC_VARS', {})
print('DC_VARS now: x=%s y=%s z=%s' % (dc.get('offset_x'), dc.get('offset_y'), dc.get('offset_z')), flush=True)

# 3) 切 T1，看生效偏移
print('\nT1:', clean(run('T1', hard_timeout=120)), flush=True)
ho, p, ext = pos()
print('T1 生效偏移 =', [round(v,3) for v in ho], flush=True)

# 4) 用同一球心做残留测量（不重启，sensor_location 仍在内存里）
print('定位:', clean(run('_BALL_MOVE_ABOVE', hard_timeout=120)), flush=True)
r = run('TOOL_CALIBRATE_TOOL_OFFSET', wait_pattern=r'Tool offset is|!!|Move out of range')
print('MEASURE:', clean(r), flush=True)
m = re.search(r'Tool offset is ([\d.,-]+)', r)
Ra = [float(x) for x in m.group(1).split(',')] if m else None
print('>>> 纠正后残留 =', Ra, flush=True)

# 5) 再跑一次，看重复性
r2 = run('TOOL_CALIBRATE_TOOL_OFFSET', wait_pattern=r'Tool offset is|!!|Move out of range')
print('MEASURE2:', clean(r2), flush=True)
m2 = re.search(r'Tool offset is ([\d.,-]+)', r2)
Ra2 = [float(x) for x in m2.group(1).split(',')] if m2 else None
print('>>> 第二次残留 =', Ra2, flush=True)

# 6) 收尾
print('\nT0:', clean(run('T0', hard_timeout=120)), flush=True)
run('G0 Z40 F3000')
ho, p, ext = pos()
print('最终 origin=%s pos=%s' % ([round(v,3) for v in ho], [round(v,3) for v in p]), flush=True)
