import zmq
import time
from scanFreq import scan_given_freq

context = zmq.Context()
socket = context.socket(zmq.DEALER)
socket.connect("tcp://172.21.5.1:5555")

while True:
    socket.send_json("connection")
    freqs = [5805, 5765]
    currentFreq = 5765
    currentBSSID = "50:26:ef:cf:0f:f3"
    targetSSID = "6G_OpenLab_MEC"
    stationMac = "50:26:ef:ce:f4:75"
    stationInfo = scan_given_freq(stationMac, freqs, currentFreq, currentBSSID,targetSSID)
    print("station info is: ", stationInfo)
    socket.send_json(stationInfo)
    time.sleep(1)
