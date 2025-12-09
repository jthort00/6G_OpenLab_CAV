import sys
import time
from pyroute2 import IPRoute
import math
import subprocess
from pyroute2.iwutil import IW
from pyroute2.netlink import NLM_F_REQUEST
from pyroute2.netlink import NLM_F_DUMP
from pyroute2.netlink.nl80211 import nl80211cmd
from pyroute2.netlink.nl80211 import NL80211_NAMES
from getInfoFromConn import get_info_current_con
import csv
import datetime

ifname = "wlP1p1s0"
iw = IW()
ip = IPRoute()
ifindex = ip.link_lookup(ifname=ifname)[0]
ip.close()

def scan_given_freq(targetSSID):
 subprocess.run(["sudo", "iw", "dev", ifname, "scan"],
 check=True,
 stdout=subprocess.DEVNULL,
 stderr=subprocess.DEVNULL)
 msg = nl80211cmd()
 msg['cmd'] = NL80211_NAMES['NL80211_CMD_GET_SCAN']
 msg['attrs'] = [['NL80211_ATTR_IFINDEX', ifindex]]

 scan_dump = iw.nlm_request(
     msg, msg_type=iw.prid, msg_flags=NLM_F_REQUEST | NLM_F_DUMP
 )
 station_info = []
 for network in scan_dump:
     for attr in network['attrs']:
         if attr[0] == 'NL80211_ATTR_BSS':
             bss = dict(attr[1]['attrs'])
             if bss['NL80211_BSS_INFORMATION_ELEMENTS']['SSID'].decode("utf-8") == targetSSID:
                 current_station = {
                     "bssid": bss['NL80211_BSS_BSSID'],
                     "signal_strength": bss['NL80211_BSS_SIGNAL_MBM']['SIGNAL_STRENGTH']['VALUE'],
                 }
                 station_info.append(current_station)
 print("SCAN")
 return station_info

def main():
    try:
        with open('resultsSecondScan.csv', 'a', newline='') as csvfile:
            fieldnames = ['time','FEC2', 'FEC3', 'FEC4', 'FEC5', 'FEC6', 'FEC7', 'FEC8',
                          'FEC9', 'FEC10', 'FEC11', 'FEC12', 'FEC13', 'FEC14', 'FEC15', 'FEC16', 'FEC17', 'FEC18']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            while True:
                scan = scan_given_freq("6G_OpenLab_MEC")
                realTime =  datetime.datetime.fromtimestamp(time.time()).strftime('%Y-%m-%d %H:%M:%S')
                print(realTime)
                with open('names.csv', 'a', newline='') as csvfile:
                    for s in scan:
                        if s['bssid'] == "50:26:ef:cf:13:2b":
                            writer.writerow({'time': realTime,'FEC2': s["signal_strength"]})
                            print("FEC2")
                        elif s['bssid'] == "50:26:ef:cf:11:db":
                            writer.writerow({'time': realTime,'FEC3': s["signal_strength"]})
                            print("FEC3")
                        elif s['bssid'] == "50:26:ef:":
                            writer.writerow({'time': realTime,'FEC4': s["signal_strength"]})
                            print("FEC4")
                        elif s['bssid'] == "50:26:ef:ce:fe:7f":
                            writer.writerow({'time': realTime,'FEC5': s["signal_strength"]})
                            print("FEC5")
                        elif s['bssid'] == "50:26:ef:cf:14:2f":
                            writer.writerow({'time': realTime,'FEC6': s["signal_strength"]})
                            print("FEC6")
                        elif s['bssid'] == "50:26:ef:cf:0f:33":
                            writer.writerow({'time': realTime,'FEC7': s["signal_strength"]})
                            print("FEC7")
                        elif s['bssid'] == "":
                            writer.writerow({'time': realTime,'FEC8': s["signal_strength"]})
                            print("FEC8")
                        elif s['bssid'] == "":
                            writer.writerow({'time': realTime,'FEC9': s["signal_strength"]})
                            print("FEC9")
                        elif s['bssid'] == "50:26:ef:cf:0f:7b":
                            writer.writerow({'time': realTime,'FEC10': s["signal_strength"]})
                            print("FEC10")
                        elif s['bssid'] == "50:26:ef:cf:00:6d":
                            writer.writerow({'time': realTime,'FEC11': s["signal_strength"]})
                            print("FEC11")
                        elif s['bssid'] == "50:26:ef:cf:10:33":
                            writer.writerow({'time': realTime,'FEC12': s["signal_strength"]})
                            print("FEC12")
                        elif s['bssid'] == "50:26:ef:ce:ff:17":
                            writer.writerow({'time': realTime,'FEC13': s["signal_strength"]})
                            print("FEC13")
                        elif s['bssid'] == "50:26:ef:cf:18:af":
                            writer.writerow({'time': realTime,'FEC14': s["signal_strength"]})
                            print("FEC14")
                        elif s['bssid'] == "50:26:ef:cf:13:27":
                            writer.writerow({'time': realTime,'FEC15': s["signal_strength"]})
                            print("FEC15")
                        elif s['bssid'] == "50:26:ef:cf:0e:d3":
                            writer.writerow({'time': realTime,'FEC16': s["signal_strength"]})
                            print("FEC16")
                        elif s['bssid'] == "50:26:ef:cf:13:37":
                            writer.writerow({'time': realTime,'FEC17': s["signal_strength"]})
                            print("FEC17")
                        elif s['bssid'] == "50:26:ef:cf:0d:d7":
                            writer.writerow({'time': realTime,'FEC18': s["signal_strength"]})
                            print("FEC18")
    except KeyboardInterrupt:
        print("\nKeyboard interrupt detected. Closing IW connection and exiting...")
    finally:
        iw.close()
if __name__ == "__main__":
    main()

