import subprocess
import time
import math

# paràmetres globals que tens al fitxer original
ifname = "wlP1p1s0"

def _wpa_scan_results(iface="wlP1p1s0"):
    """Retorna la sortida de `wpa_cli scan_results` com a llista de tuples:
       (bssid, freq(int), signal(int), flags, ssid)
    """
    out = subprocess.check_output(["sudo", "wpa_cli", "-i", iface, "scan_results"], text=True)
    lines = out.strip().splitlines()
    # la primera línia és l'encapçalament (bssid / freq / signal / flags / ssid)
    results = []
    for line in lines[1:]:
        # separar només en 5 camps: bssid, freq, signal, flags, ssid (ssid pot tenir espais)
        parts = line.split(None, 4)
        if len(parts) < 5:
            continue
        bssid, freq_s, signal_s, flags, ssid = parts
        try:
            freq = int(freq_s)
            signal = int(signal_s)
        except ValueError:
            continue
        results.append((bssid, freq, signal, flags, ssid))
    return results

def scan_given_freq(stationMac, freqs, currentFreq, currentBSSID, targetSSID,
                    iface="wlP1p1s0", timeout=6.0, poll_interval=0.5):
    """
    Escaneja utilitzant wpa_cli per evitar tallar la connexió.
    - freqs: llista de freqüències (Hz)
    - currentFreq: freqüència actual (Hz)
    - currentBSSID: bssid actual (string)
    - targetSSID: SSID que filtrem
    Retorna la mateixa estructura que abans o None.
    """
    # filtrar 0s i duplicats
    valid_freqs = sorted({int(f) for f in freqs if f and int(f) > 0})

    if not valid_freqs:
        return None

    # 1) llegir resultats actuals (cache) per poder detectar canvi
    try:
        prev = _wpa_scan_results(iface)
    except subprocess.CalledProcessError:
        prev = []

    # 2) demanar scan (wpa_cli fa el scan en background i retorna OK)
    cmd = ["sudo", "wpa_cli", "-i", iface, "scan", "freq"] + [str(f) for f in valid_freqs]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError as e:
        # si wpa_cli rebutja la comanda, fem fallback retornant None
        print(f"[scan_given_freq] wpa_cli scan failed: {e}")
        return None

    # 3) poll results fins que canviïn o fins timeout
    deadline = time.time() + timeout
    results = prev
    while time.time() < deadline:
        try:
            results = _wpa_scan_results(iface)
        except subprocess.CalledProcessError:
            results = []
        # si hi ha més entrades que abans o diferent ordre, assumim que hi ha nova info
        if len(results) != len(prev) or (results and prev and results[0] != prev[0]):
            break
        time.sleep(poll_interval)

    # 4) parsejar i filtrar per SSID i per freq (només freqüències que volem)
    station_info = []
    currentPower = 0.0
    for bssid, freq, signal, flags, ssid in results:
        if ssid != targetSSID:
            continue
        # trobar si és el BSSID actual per calcular currentPower
        if freq == int(currentFreq) and bssid.lower() == currentBSSID.lower():
            # signal és en dBm normalment (ex: -53)
            currentPower = math.pow(10, signal / 10) / 1000.0
        # només afegim APs que estiguin a les fréq sol·licitades (o si vols tots, comenta la següent línia)
        if freq == 0:
            continue
        station_info.append({
            "bssid": bssid,
            "signal_strength": signal,
            "signal_relation_to_current_one": 0  # s'omplirà després si tenim currentPower
        })

    # 5) calcular relació de senyal i retornar la mateixa estructura que abans
    if currentPower != 0 and station_info:
        print("List of stations: " + str(station_info))
        for sta in station_info:
            # transformar dBm a potència linear compatible amb el càlcul anterior:
            sta_power = math.pow(10, sta['signal_strength'] / 10) / 1000.0
            sta['signal_relation_to_current_one'] = sta_power / currentPower
            print("THE RELATION TO CURRENT ONE IS " + str(sta['signal_relation_to_current_one']))
        return {
            "station_MAC": stationMac,
            "APs_seen": station_info
        }
    else:
        # si no hem trobat la referència al BSSID actual o no hi ha APs d'interès
        return None

