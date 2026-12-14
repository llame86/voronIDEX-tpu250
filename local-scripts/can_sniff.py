import socket, struct, time, collections, sys

CAN_RAW=1; PF_CAN=29; CAN_RAW_FILTER=1
s=socket.socket(PF_CAN, socket.SOCK_RAW, CAN_RAW)
s.bind(('can0',))
s.settimeout(0.5)
cnt=collections.Counter(); samples={}
t0=time.time()
while time.time()-t0 < 6.0:
    try:
        data=s.recv(16)
    except socket.timeout:
        continue
    cid, dlc, pad, d0,d1,d2,d3,d4,d5,d6,d7 = struct.unpack('=IB3x8B', data)
    cnt[cid]+=1
    if cid not in samples:
        samples[cid]=bytes([d0,d1,d2,d3,d4,d5,d6,d7])[:dlc].hex()
print('can0 6 秒内收到 %d 帧，%d 个不同 ID'%(sum(cnt.values()), len(cnt)))
for cid,n in cnt.most_common(20):
    print('  ID 0x%03X  x%-4d  样例数据 %s'%(cid,n,samples[cid]))
