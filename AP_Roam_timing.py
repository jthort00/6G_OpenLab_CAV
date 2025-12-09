import subprocess
import time

def fast_roam(bssid, freq, interface="wlP1p1s0"):
    """
    Attempts fast roam to a specific BSSID on a given frequency.
    Uses iw for scanning (faster) and wpa_cli for roaming.
    
    Args:
        bssid (str): The BSSID to roam to
        freq (str): The frequency in MHz
        interface (str): The wireless interface
    
    Returns:
        bool: True if successful, False otherwise
    """
    # Input validation
    if not bssid or not freq:
        print("Usage: fast_roam <BSSID> <FREQ>")
        return False
    
    print("[INFO] Scanning...")
    try:
        time1 = time.perf_counter()
        # Using iw for faster scanning
        scan_cmd = f"sudo /usr/sbin/iw dev {interface} scan freq {freq}"
        scan_result = subprocess.run(scan_cmd, shell=True, check=True,
                                   capture_output=True, text=True)
        timescan=time.perf_counter()
        print(f"Time taken to scan: {timescan - time1} seconds")
        print(f"[INFO] Attempting fast roam to BSSID {bssid} on frequency {freq} MHz...")
        
        # Using wpa_cli for roaming as requested

        # NO CAL
        #pmksa_cmd = f"sudo /usr/sbin/wpa_cli -i {interface} pmksa_flush"
        #subprocess.run(pmksa_cmd, shell=True,
        #                           capture_output=True, text=True)
        #time.sleep(0.5)

        roam_cmd = f"sudo /usr/sbin/wpa_cli -i {interface} roam {bssid} freq {freq}"
        roam_result = subprocess.run(roam_cmd, shell=True,
                                   capture_output=True, text=True)
        
        if roam_result.returncode == 0:
            time2 = time.perf_counter()
            print(f"Time taken: {time2-time1} seconds")
            print("[SUCCESS] Roam command executed successfully")
            return True
        else:
            print(f"[ERROR] Roam failed: {roam_result.stderr}")
            return False
            
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Scan command failed: {e.stderr}")
        return False
    except Exception as e:
        print(f"[ERROR] Unexpected error: {str(e)}")
        return False

# Example usage:
# fast_roam("AA:BB:CC:DD:EE:FF", "2412")

#fast_roam('50:26:ef:cf:0f:43','5955')
#fast_roam('50:26:ef:cf:14:eb','6035')
#fast_roam('50:26:ef:cf:0f:f3','6115')



#fast_roam('50:26:ef:cf:14:eb','5765')
#fast_roam('50:26:ef:cf:0f:f3','5765')
fast_roam('50:26:ef:cf:0f:43','5180')
