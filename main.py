import zmq
import time
from getInfoFromConn import get_info_current_con
from scanFreq import scan_given_freq
import netifaces
import json
import threading
import queue
from AP_Roam_timing import fast_roam
from geopy.distance import geodesic
import pygame
import pygame.camera
import io
from PIL import Image
from CAV_control import connect_CAV, arm_CAV, goto_position, stop_CAV, disarm_CAV, get_position
import configparser

def initialize():
    global context, socket, socket2, senderQueue, senderQueue2, stop_event_for_AP_Info, stop_event_for_live_video
    global stop_event_for_current_Info, stop_event_for_requesting_next_hop 
    global poller, threadToGetAndSendInfo, threadToGetConInfo, threadToGetAndSendLiveVideo
    global threadToRequestNextHop, dest_LAT, dest_LON, lat, lon
    global connected, con, mac, currentAPIp, connectedEndpoint, currentBSSID
    global vehicle
    global requestedNextHop
    global exterior
    
    requestedNextHop=False
    config = configparser.ConfigParser()
    config.read("config.ini")
    exterior = int(config.get("general","exterior", fallback=0))
    
    if exterior == 1:
        connect_CAV()

    context = zmq.Context()
    socket = context.socket(zmq.DEALER)
    socket2 = context.socket(zmq.DEALER)
    
    if exterior == 1:
        socket.connect("tcp://172.21.0.2:30255")
    else:
        socket.conect("tcp://172.21.5.46:5555")


    mac = netifaces.ifaddresses("wlP1p1s0")[17][0]['addr']

    con = get_info_current_con()
    currentAPIp = ""
    connected = False
    senderQueue = queue.Queue()
    senderQueue2 = queue.Queue()
    stop_event_for_AP_Info = threading.Event()
    stop_event_for_live_video = threading.Event()
    stop_event_for_current_Info = threading.Event()
    stop_event_for_requesting_next_hop = threading.Event()
    poller = zmq.Poller()
    poller.register(socket, zmq.POLLIN)
    threadToGetAndSendInfo = None
    threadToGetConInfo = None
    threadToRequestNextHop = None
    threadToGetAndSendLiveVideo = None
    dest_LAT = 0
    dest_LON = 0
    lat = 0
    lon = 0
    audio = int(input("Enter how many audio fluxes you want to send: "))
    video = int(input("Enter how many video fluxes you want to send: "))
    #data = input("Enter how many data fluxes you want to send: ")
    totalThroughput = audio*2000000 + audio*100000 # + data
    print("in total you want to send:\n ",audio," audio fluxes\n ", video, " video fluxes\n") #, data, " data fluxes")
    print("in total: ", totalThroughput/1000000, " Mbps")
    origin = int(input("Enter origin "))
    destination = int(input("Enter destination: "))
    con = get_info_current_con()
    currentBSSID = con['bssid']
    sta = {
        "mac": mac,
        "current_AP":con['bssid'],
        "throughput_required": totalThroughput,
        "origin": origin,
        "destination": destination
    }
    initialMSG = {
        "action": "connection",
        "sta": sta
    }
    socket.send_json(initialMSG)
    if exterior == 1:
        arm_CAV()

def send_info_of_current_conn(stop_event, senderQueue):
    global currentBSSID
    while not stop_event.is_set():
        con = get_info_current_con()
        msg = {
            "action": "STA_con_info",
            "STA_con_info" : {
                "station_MAC'": mac,
                "con_data": con
            }
        }
        currentBSSID = con['bssid']
        senderQueue.put(msg)
        time.sleep(2)

def get_and_send_current_info_of_other_APs(currentFreq, freqs, stop_event, senderQueue):
    global currentBSSID
    while not stop_event.is_set():
        targetSSID = "6G_OpenLab_MEC"
        stationInfo = scan_given_freq(mac, freqs,currentFreq, currentBSSID, targetSSID)
        if stationInfo != None and not stop_event.is_set():
            msg = {
                "action" : "STA_info",
                "STA_info": stationInfo
            }
            senderQueue.put(msg)
        time.sleep(2)

def request_next_hop(stop_event, senderQueue):
    global dest_LAT, dest_LON
    global lat, lon
    global requestedNextHop
    while not stop_event.is_set():
        if exterior == 1:
            [lat, lon] = get_position()
            distance = geodesic((lat, lon), (dest_LAT, dest_LON)).meters
        else:
            distance = 0.1
            input("Press Enter...")
        #time.sleep(5)
        if distance <=2 and requestedNextHop==False:
            print("requesting_next_node")
            senderQueue.put({
                "action": "req_next_hop",
                "mac": mac
            })
            requestedNextHop=True
            
class Capture:
    def __init__(self):
        self.size = (640,480)
        self.display = pygame.display.set_mode(self.size, 0)
        self.clist = pygame.camera.list_cameras()
        if not self.clist:
            raise ValueError("Sorry, no cameras detected.")
        self.cam = pygame.camera.Camera(self.clist[0], self.size)
        self.cam.start()
        self.snapshot = pygame.surface.Surface(self.size, 0, self.display)

    def get_and_flip(self, senderQueue2):
        if self.cam.query_image():
            self.snapshot = self.cam.get_image(self.snapshot)

            w, h = self.snapshot.get_size()
            raw_bytes = pygame.image.tostring(self.snapshot, "RGB")
            img = Image.frombytes("RGB", (w, h), raw_bytes)
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=80)   # 80 = good for streaming
            jpeg_bytes = buffer.getvalue()
            senderQueue2.put(jpeg_bytes)
            print("senderQueue")
            print(senderQueue2.qsize())
            #socket_video.send(jpeg_bytes)
        self.display.blit(self.snapshot, (0,0))
        pygame.display.flip()

    def main(self, senderQueue2, fps):
        going = True
        clock = pygame.time.Clock()
        while going:
            events = pygame.event.get()
            for e in events:
                if e.type == pygame.QUIT:
                    self.cam.stop()
                    going = False
            self.get_and_flip(senderQueue2)
            clock.tick(fps)

            
def get_and_send_live_video(stop_event, senderQueue2):
    while not stop_event.is_set():
        pygame.camera.init()
        video = Capture()
        video.main(senderQueue2, 30)


def main_loop():
    global connected, threadToGetAndSendInfo, threadToGetConInfo, threadToRequestNextHop, threadToGetAndSendLiveVideo
    global dest_LAT, dest_LON, socket, socket2, senderQueue2, requestedNextHop
    running = True
    while running is True:
        socks = dict(poller.poll(timeout=10))
        if socket in socks and socks[socket] == zmq.POLLIN:
            parts = socket.recv_multipart()
            for part in parts:
                if part:
                    try:
                        data2 = json.loads(part.decode('utf-8'))
                        print("Action received: " + data2.get('action'))
                        if data2.get('action') == "scan":
                            freqs = data2.get('freq')
                            currentFreq = data2.get('currentFreq')
                            currentBSSID = data2.get('currentBSSID')
                            currentAPIp = data2.get('currentIP')
                            connectedEndpoint = f"tcp://{currentAPIp}:5556"
                            socket2.connect(connectedEndpoint)
                            print(connectedEndpoint)
                            connected = True
                            if threadToGetAndSendLiveVideo and threadToGetAndSendLiveVideo.is_alive():
                                stop_event_for_live_video.set()
                                threadToGetAndSendLiveVideo.join()
                            stop_event_for_live_video.clear()
                            threadToGetAndSendLiveVideo = threading.Thread(target=get_and_send_live_video, args=(stop_event_for_live_video, senderQueue2))
                            threadToGetAndSendLiveVideo.start()
                            if threadToGetAndSendInfo and threadToGetAndSendInfo.is_alive():
                                stop_event_for_AP_Info.set()
                                threadToGetAndSendInfo.join()
                            stop_event_for_AP_Info.clear()
                            threadToGetAndSendInfo = threading.Thread(target=get_and_send_current_info_of_other_APs, args=(currentFreq, freqs, stop_event_for_AP_Info, senderQueue))
                            threadToGetAndSendInfo.start()
                        if data2.get('action') == "stop_scan":
                            stop_event_for_AP_Info.set()
                            threadToGetAndSendInfo.join()
                            threadToGetAndSendInfo = None
                            print("threadToGetAndSendInfo stopped")
                        if data2.get('action') == "stop_current_info":
                            stop_event_for_current_Info.set()
                            threadToGetConInfo.join()
                            threadToGetConInfo = None
                            print("threadToGetConnInfo stopped")
                        if data2.get('action') == "current_info":
                            if threadToGetConInfo and threadToGetConInfo.is_alive():
                                stop_event_for_current_Info.set()
                                threadToGetConInfo.join()
                            stop_event_for_current_Info.clear()
                            threadToGetConInfo = threading.Thread(target=send_info_of_current_conn, args=(stop_event_for_current_Info, senderQueue))
                            threadToGetConInfo.start()
                        if data2.get('action') == 'handover':
                            print(currentAPIp)
                            if connectedEndpoint:
                                try:
                                    socket2.disconnect(connectedEndpoint)
                                    
                                except zmq.ZMQError as e:
                                    print(f"Failed to disconnect from {connected_endpoint}: {e}")
                                connected_endpoint = ""
                            print("Handover")
                            connected = False
                            if threadToGetAndSendInfo and threadToGetAndSendInfo.is_alive():
                                stop_event_for_AP_Info.set()
                                threadToGetAndSendInfo.join()
                            stop_event_for_AP_Info.clear()
                            if threadToGetConInfo and threadToGetConInfo.is_alive():
                                stop_event_for_current_Info.set()
                                threadToGetConInfo.join()
                            stop_event_for_current_Info.clear()
                            data = data2.get('data')
                            target_bssid = data.get('bssid')
                            target_freq = data.get('freq')
                            fast_roam(target_bssid,target_freq)
                            msg = {
                                'action': 'handover_completed',
                                'data' : {
                                    'mac': mac,
                                    'freq': target_freq,
                                    'bssid': target_bssid
                                }
                            }
                            socket.send_json(msg)
                        if data2.get('action') == 'next_hop':
                            nextHop = data2.get('data')['next_hop_node']
                            dest_LAT = data2.get('data')['next_hop_lat']
                            dest_LON = data2.get('data')['next_hop_long']
                            print("Driving to: Node", str(nextHop) + " (" + str(dest_LAT) + ", " + str(dest_LON)+")")
                            if exterior == 1:
                                goto_position(dest_LAT, dest_LON)
                            requestedNextHop = False
                            if threadToRequestNextHop and threadToRequestNextHop.is_alive():
                                stop_event_for_requesting_next_hop.set()
                                threadToRequestNextHop.join()
                            stop_event_for_requesting_next_hop.clear()
                            threadToRequestNextHop = threading.Thread(target=request_next_hop, args=(stop_event_for_requesting_next_hop, senderQueue))
                            threadToRequestNextHop.start()
                        if data2.get('action') == 'destination_reached':
                            stop_event_for_requesting_next_hop.set()
                            if threadToRequestNextHop:
                                threadToRequestNextHop.join()
                                threadToRequestNextHop = None
                            if threadToGetAndSendInfo and threadToGetAndSendInfo.is_alive():
                                stop_event_for_AP_Info.set()
                                threadToGetAndSendInfo.join()
                            if threadToGetConInfo and threadToGetConInfo.is_alive():
                                stop_event_for_current_Info.set()
                                threadToGetConInfo.join()
                            if exterior == 1:
                                stop_CAV()
                                disarm_CAV()
                            running = False
                    except json.JSONDecodeError as e:
                        print("JSON decode error:", e)
        if connected:
            try:
                reply = socket2.recv_multipart(flags=zmq.NOBLOCK)
                decoded = [frame.decode() for frame in reply]
                print("FEC replied:", decoded)
            except zmq.Again:
                pass
            #socket2.send_json("yeyeyeyeye")
        try:
            while True:
                msg = senderQueue.get_nowait()
                socket.send_json(msg)
        except queue.Empty:
            continue
        try:
            while True:
                msg = senderQueue2.get_nowait()
                socket2.send(msg)
                ptiny("SENDED MESSAGE FROM QUEUE")
        except queue.Empty:
            print("QUEUE_2_EMPTY")
            continue

if __name__ == "__main__":
    initialize()
    main_loop()
