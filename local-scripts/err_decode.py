import can, time, struct

FLAGS = {
    0x00000001:"TX_TIMEOUT", 0x00000002:"LOST_ARBITRATION", 0x00000004:"CONTROLLER",
    0x00000008:"PROTOCOL",   0x00000010:"TRANSCEIVER",     0x00000020:"NO_ACK",
    0x00000040:"BUS_OFF",    0x00000080:"BUS_ERROR",       0x00000100:"RESTARTED",
    0x00000200:"COUNTERS",
}
CTRL = {0x01:"RX_OVERFLOW",0x02:"TX_OVERFLOW",0x04:"RX_WARNING",0x08:"TX_WARNING",
        0x10:"RX_PASSIVE",0x20:"TX_PASSIVE",0x40:"RX_ACTIVE",0x80:"TX_ACTIVE"}
PROT = {0x01:"BAD_STUFF",0x02:"BAD_FORM",0x04:"BAD_ACK",0x08:"BIT1",
        0x10:"BIT0",0x20:"CRC"}

b = can.Bus(interface="socketcan", channel="can0")
print("== 初始状态:", b.state)

# 发 3 帧，收集返回的错误帧
sent = 0
for i in range(3):
    try:
        b.send(can.Message(arbitration_id=0x1a0+i, is_extended_id=False, data=[i,0x11,0x22,0x33]))
        sent += 1
    except Exception as e:
        print("SEND FAIL:", type(e).__name__, e)
    time.sleep(0.3)

seen=[]
t=time.time()
while time.time()-t < 2.5:
    m = b.recv(timeout=0.25)
    if m is None: continue
    if m.is_error_frame:
        raw = bytes(m.data)
        pad = raw + b"\x00"*(8-len(raw))
        flags = struct.unpack(">I", pad[0:4])[0]
        names=[v for k,v in FLAGS.items() if flags & k]
        extra=""
        if flags & 0x04 and len(pad)>=6:
            c=pad[5]; extra += " ctrl=["+",".join(v for k,v in CTRL.items() if c&k)+"]"
        if flags & 0x08 and len(pad)>=7:
            p=pad[6]; extra += " prot=["+",".join(v for k,v in PROT.items() if p&k)+"]"
        seen.append((hex(flags), names, raw.hex(), extra))
    else:
        seen.append(("DATA", hex(m.arbitration_id), bytes(m.data).hex(), ""))

print("== 发送成功:", sent)
print("== 收到:", len(seen), "条")
for s in seen[:12]:
    print("   ", s)
print("== 结束状态:", b.state)
b.shutdown()
