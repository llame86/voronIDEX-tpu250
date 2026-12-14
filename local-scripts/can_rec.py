import os, re, time, json, urllib.request

LOG='/home/pi/printer_data/logs/klippy.log'
OUT='/home/pi/can_loss_print.csv'
HDR='type,klippy_t,wall,state,progress,name,a,b,c,d\n'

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

new = not os.path.exists(OUT)
f=open(OUT,'a',buffering=1)
if new: f.write(HDR)
fh=open(LOG,'r',errors='replace')
fh.seek(0,2)

last_if=0.0; idle=0; t0=time.time(); nrow=0
while time.time()-t0 < 6*3600:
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
                idle=0
            else:
                idle+=1
                if idle>=3: break
            v=can0()
            f.write('if,%.0f,%s,%s,%s,-,%s\n'%(time.time(), time.strftime('%H:%M:%S'), st, pr, ','.join(str(x) for x in v)))
            nrow+=1
        continue
    m=pat.match(line)
    if not m: continue
    tk=m.group(1)
    wall=time.strftime('%H:%M:%S')
    for mm in mcu_pat.finditer(line):
        f.write('mcu,%s,%s,-,-,%s,%s,%s,%s,%s\n'%(tk, wall, mm.group(1), mm.group(2), mm.group(3), mm.group(4), mm.group(5)))
        nrow+=1
f.write('end,%.0f,%s,stopped,-,-\n'%(time.time(), time.strftime('%H:%M:%S')))
f.close()
