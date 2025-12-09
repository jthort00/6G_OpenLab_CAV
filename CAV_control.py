from dronekit import connect, VehicleMode, LocationGlobalRelative
import time


def connect_CAV(connection_string='/dev/ttyACM0'):
    global vehicle
    print("Connecting to vehicle at " + connection_string + " ...")
    vehicle = connect(connection_string, wait_ready=True)
    return vehicle

def arm_CAV():
     print("Arming vehicle ...")
     vehicle.mode = VehicleMode("GUIDED")
     vehicle.armed = True

     while not vehicle.armed:
         print("Waiting for vehicle to arm...")
         time.sleep(1)
     print("Vehicle armed and ready")

def goto_position(lat,lon):
    target_location = LocationGlobalRelative(lat,lon,0)
    print(f"Going to position: {lat}, {lon}")
    vehicle.simple_goto(target_location)
    
def get_position():
    loc = vehicle.location.global_frame
    if loc.lat is not None and loc.lon is not None:
        return [loc.lat, loc.lon]
    else:
        return [0,0]
    
def stop_CAV():
    print("Stopping rover...")
    vehicle.mode = VehicleMode("HOLD")

def disarm_CAV():
    print("Disarming rover...")
    vehicle.armed = False
    while vehicle.armed:
        print("Waiting for vehicle to disarm...")
        time.sleep(1)
    print("Vehicle disarmed")
