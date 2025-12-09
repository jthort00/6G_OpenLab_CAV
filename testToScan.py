# main.py

from scanFreq import scan_wifi_by_freq

frequencies = [5745]
target_bssids = {"50:26:ef:cf:0f:43"}

results = scan_wifi_by_freq(frequencies, target_bssids)

for ap in results:
    print(f"BSSID: {ap['bssid']} | Freq: {ap['freq']} MHz | Signal: {ap['signal_dbm']} dBm")
