import subprocess
import time

def get_info_current_con(iface="wlP1p1s0"):
    """
    Retorna un diccionari amb la informació de l'estació actual.
    Manté les mateixes claus i format que la funció original amb pyroute2.
    Reintenta fins a 5 vegades si no hi ha connexió.
    Retorna None si no hi ha connexió després dels intents.
    """
    for attempt in range(10):
        try:
            output = subprocess.check_output(
                ["iw", "dev", iface, "station", "dump"], text=True
            )
        except subprocess.CalledProcessError:
            output = ""

        con = None
        current_sta = {}
        for line in output.splitlines():
            line = line.strip()
            if line.startswith("Station"):
                mac = line.split()[1]
                current_sta["bssid"] = mac
            elif line.startswith("signal:"):
                current_sta["Signal (dBm)"] = int(line.split()[1])
            elif line.startswith("tx bitrate:"):
                rate_str = line[len("tx bitrate:"):].strip().split()[0]
                current_sta["TX bitrate"] = (float(rate_str), "Mbps")
            elif line.startswith("rx bitrate:"):
                rate_str = line[len("rx bitrate:"):].strip().split()[0]
                current_sta["RX bitrate"] = (float(rate_str), "Mbps")
            elif line.startswith("tx bytes:"):
                current_sta["Bytes transmitted"] = int(line.split()[2])
            elif line.startswith("rx bytes:"):
                current_sta["Bytes received"] = int(line.split()[2])

        if current_sta:
            con = current_sta
            return con
        else:
            time.sleep(0.5)  # petit delay abans de tornar-ho a intentar

    print("Get current conn error")
    return None

