import os, re, time, json, urllib.request

LOG='/home/pi/printer_data/logs/klippy.log'
OUT='/home/pi/can_loss_print.csv'

def klippy(path):
    try:
        with urllib.request.urlopen('http://127.0.0.1'+path, timeout=10) as r:
            return json.load(r)
    except Exception:
        return None

def can0():
    v=[]
    for k in ('rx_packets','tx_packets','rx_errors','tx_errors'):
        try: v.append(int(open('/sys/class/net/can0/statistics/'+k).read().strip()))
        except Exception: v.append(-1)
    return v

pat=re.compile(r'^Stats ([\d.]+):')
mcu_pat=re.compile(r'([A-Za-z0-9_]+): mcu_awake=.*?bytes_write=(\d+) bytes_read=(\d+) bytes_retransmit=(\d+) bytes_invalid=(\d+)')

f=open(OUT,'a',buffering=1)
if os.path.getsize(OUT)==0:
    f.write('type,klippy_t,wall,state,progress,name,a,b,c,d\n')
f.write('start,%.0f,%s,recorder-restart,-,-\n'%(time.time(), time.strftime('%H:%M:%S')))

fh=open(LOG,'r',errors='replace')
fh.seek(0,2)

last_if=0.0; idle_since=None; t0=time.time(); prev_state=None
IDLE_EXIT=1200.0   # 连续 20 分钟非打印才退出（兼容取消后重开）
while time.time()-t0 < 8*3600:
    line=fh.readline()
    if not line:
        time.sleep(0.4)
        now=time.time()
        if now-last_if >= 10:
            last_if=now
            st='?'; pr=0
            r=klippy('/printer/objects/query?print_stats&display_status')
            if r:
                s=r['result']['status']
                st=s['print_stats']['state']; pr=round(s['display_status'].get('progress',0),4)
            if st in ('printing','paused'):
                idle_since=None
            else:
                if idle_since is None: idle_since=now
                elif now-idle_since>IDLE_EXIT: break
            v=can0()
            f.write('if,%.0f,%s,%s,%s,-,%s\n'%(now, time.strftime('%H:%M:%S'), st, pr, ','.join(str(x) for x in v)))
            if st!=prev_state:
                prev_state=st
        continue
    m=pat.match(line)
    if not m: continue
    tk=m.group(1); wall=time.strftime('%H:%M:%S')
    for mm in mcu_pat.finditer(line):
        f.write('mcu,%s,%s,-,-,%s,%s,%s,%s,%s\n'%(tk, wall, mm.group(1), mm.group(2), mm.group(3), mm.group(4), mm.group(5)))
f.write('end,%.0f,%s,recorder-stop,-,-\n'%(time.time(), time.strftime('%H:%M:%S')))
f.close()
