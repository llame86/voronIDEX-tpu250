import can, time, sys
mode = sys.argv[1] if len(sys.argv)>1 else "loop"
try:
    b = can.Bus(interface="socketcan", channel="can0")
except Exception as e:
    print("OPEN FAIL:", e); raise SystemExit(1)
print("state:", b.state if hasattr(b,'state') else 'n/a')
got=[]
try:
    b.send(can.Message(arbitration_id=0x123, is_extended_id=False, data=[0xDE,0xAD,0xBE,0xEF]))
    print("sent 0x123 DEADBEEF")
except Exception as e:
    print("SEND FAIL:", e)
t=time.time()
while time.time()-t < 3:
    m = b.recv(timeout=0.3)
    if m is not None:
        got.append((hex(m.arbitration_id), bytes(m.data).hex(), m.is_error_frame if hasattr(m,'is_error_frame') else '?'))
print("RECEIVED:", got)
print("COUNT:", len(got))
b.shutdown()
