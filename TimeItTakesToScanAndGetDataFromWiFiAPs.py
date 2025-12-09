import sys
import time
from pyroute2 import IPRoute
import subprocess
from pyroute2.iwutil import IW
from pyroute2.netlink import NLM_F_REQUEST
from pyroute2.netlink import NLM_F_DUMP
from pyroute2.netlink.nl80211 import nl80211cmd
from pyroute2.netlink.nl80211 import NL80211_NAMES


ifname = "wlP1p1s0"
iw = IW()
ip = IPRoute()
ifindex = ip.link_lookup(ifname=ifname)[0]
ip.close()
int = 0
timeToScanTotal = 0
timeTotalTotal = 0
print("1")
while int < 100:
 time1 = time.perf_counter()
 freqs = [5805]
 subprocess.run(["sudo", "iw", "dev", ifname, "scan", "freq"] + list(map(str, freqs)),
 check=True,
 stdout=subprocess.DEVNULL,
 stderr=subprocess.DEVNULL)
 time2 = time.perf_counter()
 msg = nl80211cmd()
 msg['cmd'] = NL80211_NAMES['NL80211_CMD_GET_SCAN']
 msg['attrs'] = [['NL80211_ATTR_IFINDEX', ifindex]]

 scan_dump = iw.nlm_request(
     msg, msg_type=iw.prid, msg_flags=NLM_F_REQUEST | NLM_F_DUMP
 )
 print("2")
 print(scan_dump)
 for network in scan_dump:
     print(network)
     for attr in network['attrs']:
         if attr[0] == 'NL80211_ATTR_BSS':
             bss = dict(attr[1]['attrs'])
             print(bss['NL80211_BSS_FREQUENCY'])
             print(bss['NL80211_BSS_INFORMATION_ELEMENTS']['SSID'].decode("utf-8"))
             #print(bss['NL80211_BSS_BSSID'])
             #print(bss['NL80211_BSS_SIGNAL_MBM']['SIGNAL_STRENGTH']['VALUE'])
             #if bss['NL80211_BSS_BSSID'] == '50:26:ef:cf:0f:f3':

 time3 = time.perf_counter()
 timeToScan = time2-time1
 timeTotal = time3-time1
 timeToScanTotal = timeToScanTotal + timeToScan
 timeTotalTotal = timeTotalTotal + timeTotal
 int = int + 1
 time.sleep(1)
iw.close()
print("median time to scan", timeToScanTotal/int)
print("median time total", timeTotalTotal/int)
