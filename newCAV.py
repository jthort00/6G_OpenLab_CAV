import collections
import collections.abc
collections.MutableMapping = collections.abc.MutableMapping
import dronekit
from dronekit import connect, VehicleMode, LocationGlobalRelative
import time


vehicle = dronekit.connect('/dev/ttyACM0',wait_ready=True)
print(" Waiting for vehicle to initialise...")
time.sleep(1)

print("Arming motors")
# Copter should arm in GUIDED mode
vehicle.mode = VehicleMode("GUIDED")
vehicle.armed = True


vehicle.airspeed = 2

print("Going towards first point for 30 seconds ...")
point1 = LocationGlobalRelative(41.275416, 1.984306, 20)
vehicle.simple_goto(point1)

while (vehicle.distance(41.275416,
                        1.984306,
                        vehicle.location.global_frame.lat,
                        vehicle.location.global_frame.lon) > 3):
    time.sleep(1)

vehicle.armed = False
