import zmq
from pyroute2 import IPRoute
from pyroute2 import IW


context = zmq.Context()
socket = context.socket(zmq.DEALER)
socket.connect("tcp://172.21.5.1:5555")
iw = IW()
ip = IPRoute()
iface_name = 'wlP1p1s0'
with IPRoute() as ipr:
    ifindex = ipr.link_lookup(ifname = iface_name)[0]
bssid = '50:26:ef:cf:0f:f3'
ssid = '6G_OpenLab_MEC'
freq = 5745
iw.associate(ifindex, bssid, ssid, freq)
"""    
try:
    interfaces = iw.get_interfaces_dump()
    ifindex = None
    for iface in interfaces:
        attrs = dict(iface.get("attrs", []))
        if attrs.get("NL80211_ATTR_IFNAME") == iface_name:
            ifindex = attrs.get("NL80211_ATTR_IFINDEX")
            break
        if ifindex is None:
            raise Exception(f"Interface {iface_name} not found")
    bssid = '50:26:ef:cf:0f:f3'
    ssid = '6G_OpenLab_MEC'
    freq = 5745
    iw.associate(ifindex, bssid, ssid, freq)
finally:
    print("uouou")
while True:
    socket.send_json("connection")
    print("connection")
    poller = zmq.Poller()
    poller.register(socket,zmq.POLLIN)
    if dict(poller.poll(timeout=1000)):
        parts = socket.recv_multipart()
        for part in parts:
            if part:
                try:
                    data2 = json.loads(part.decode('utf-8'))
                    bssid = data2.get('bssid')
                    freq = data2.get('freq')
                    ssid = data2.get('ssid')
                    handover = data2.get('handover')
                    #bssid_bytes = binascii.unhexlify(bssid.replace(":", ""))
                    if handover == 'yes' and bssid and freq:
                        print(f"Associating with {bssid} on {freq}")
                        iw.associate(IW,ifindex,bssid, ssid, freq, None)
                        iw.associate()
                except json.JSONDecodeError as e:
                    print("JSON decode error:", e)
    time.sleep(1)
"""