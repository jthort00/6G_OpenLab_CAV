from pymavlink import mavutil, mavwp
from pymavlink.dialects.v20 import common as mavlink2
import time
import sys
import math

FIX_TYPES = {
    0: "No GPS",
    1: "No Fix",
    2: "2D Fix",
    3: "3D Fix",
    4: "DGPS",
    5: "RTK Float",
    6: "RTK Fixed"
}


def connect_vehicle(port='/dev/ttyUSB0', baud=57600, max_retries=5):
    attempt = 0
    while attempt < max_retries:
        try:
            print(f"[Attempt {attempt+1}] Connecting to {port} at {baud} baud...")
            vehicle = mavutil.mavlink_connection(port, baud)
            print("Waiting for MAVLINK connection...")
            hb = vehicle.wait_heartbeat(timeout=10)
            if hb is not None:
                print(f"Connected to vehicle (sysid={vehicle.target_system}, compid={vehicle.target_component})")
                return vehicle
            else:
                attempt += 1
        except KeyboardInterrupt:
            print("Interrupted by user")
            sys.exit(0)
        except Exception as e:
            print(f"Connection error: {e}")
            attempt += 1
            time.sleep(3)
    raise RuntimeError(f"Failed to connect to vehicle at port {port} after {max_retries} attempts")


def get_gps_position(vehicle, timeout=5):
    try:
        msg = vehicle.recv_match(type='GLOBAL_POSITION_INT', blocking=True, timeout=timeout)
        if msg:
            lat = msg.lat / 1e7
            lon = msg.lon / 1e7
            alt = msg.alt / 1000
            return lat, lon, alt
        else:
            return None
    except KeyboardInterrupt:
        print("Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Error reading GPS position: {e}")
        return None


def get_gps_status(vehicle, timeout=3):
    try:
        msg = vehicle.recv_match(type='GPS_RAW_INT', blocking=True, timeout=timeout)
        if msg:
            gps_info = {
                'fix_type': msg.fix_type,
                'fix_name': FIX_TYPES.get(msg.fix_type, "Unknown"),
                'satellites_visible': msg.satellites_visible,
                'eph': msg.eph / 100.0,
                'epv': msg.epv / 100.0
            }
            return gps_info
    except Exception as e:
        print(f"Error reading GPS data: {e}")
    return None


def print_status_text(vehicle, timeout=1):
    try:
        msg = vehicle.recv_match(type='STATUSTEXT', blocking=True, timeout=timeout)
        if msg:
            severity_map = {
                0: "EMERGENCY",
                1: "ALERT",
                2: "CRITICAL",
                3: "ERROR",
                4: "WARNING",
                5: "NOTICE",
                6: "INFO",
                7: "DEBUG"
            }
            level = severity_map.get(msg.severity, "UNKNOWN")
            print(f"[{level}] {msg.text}")
    except Exception:
        pass


def print_heading(vehicle, timeout=3):
    """
    Prints the current heading (yaw) of the vehicle in degrees.
    """
    try:
        msg = vehicle.recv_match(type='VFR_HUD', blocking=True, timeout=timeout)
        if msg:
            heading = msg.heading  # heading is in degrees, 0-360
            print(f"🧭 Heading: {heading}°")
            return heading
        else:
            print("⚠️ No heading data received.")
            return None
    except Exception as e:
        print(f"Error reading heading: {e}")
        return None


def is_vehicle_armed(vehicle):
    try:
        msg = vehicle.recv_match(type='HEARTBEAT', blocking=True, timeout=3)
        if not msg:
            return False
        return bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
    except Exception as e:
        print(f"Error checking armed status: {e}")
        return False


def arm_vehicle(vehicle):
    status = get_gps_status(vehicle)
    if not status:
        print("⚠️ Cannot arm: GPS status not available.")
        return False

    if status['fix_type'] < 0:
        print(f"⚠️ Cannot arm: GPS fix too low ({status['fix_name']}). Need 3D fix or better.")
        return False

    if is_vehicle_armed(vehicle):
        print("✅ Vehicle already armed.")
        return True

    # Send arm command
    vehicle.mav.command_long_send(
        vehicle.target_system,
        vehicle.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,  # confirmation
        1,  # arm
        0,0,0,0,0,0
    )

    print("⏳ Arming vehicle...")

    # Wait and check for acknowledgement and armed state
    for _ in range(10):
        ack = vehicle.recv_match(type='COMMAND_ACK', blocking=True, timeout=1)
        if ack and ack.command == mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM:
            if ack.result == mavutil.mavlink.MAV_RESULT_ACCEPTED:
                print("✅ Arm command accepted by vehicle.")
            else:
                print(f"❌ Arm command denied with result code {ack.result}")
                return False

    for _ in range(10):
        if is_vehicle_armed(vehicle):
            print("✅ Vehicle armed.")
            return True
        time.sleep(1)

    print("❌ Failed to arm vehicle.")
    return False


def disarm_vehicle(vehicle):
    if not is_vehicle_armed(vehicle):
        print("Vehicle is already disarmed.")
        return True

    vehicle.mav.command_long_send(
        vehicle.target_system,
        vehicle.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
        0,
        0,  # 0 to disarm
        0,0,0,0,0,0
    )
    print("Disarming vehicle...")

    # Wait up to 10 seconds for disarm confirmation
    for _ in range(10):
        if not is_vehicle_armed(vehicle):
            print("Vehicle disarmed.")
            return True
        time.sleep(1)

    print("Failed to disarm vehicle.")
    return False



def set_mode(vehicle, mode='MANUAL', timeout=10):
    """
    Canvia el mode del vehicle i comprova que s'ha aplicat correctament.
    :param vehicle: connexió MAVLink
    :param mode: mode desitjat (string, ex: 'GUIDED', 'AUTO', 'MANUAL')
    :param timeout: temps màxim d'espera en segons
    :return: True si el canvi ha estat confirmat, False altrament
    """
    mode_id = vehicle.mode_mapping().get(mode)
    if mode_id is None:
        print(f"❌ Mode {mode} not found in mapping.")
        return False

    print(f"➡️ Requesting mode change to {mode}...")
    vehicle.mav.set_mode_send(
        vehicle.target_system,
        mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
        mode_id
    )

    start_time = time.time()
    while time.time() - start_time < timeout:
        msg = vehicle.recv_match(type='HEARTBEAT', blocking=True, timeout=1)
        if msg:
            current_mode = mavutil.mode_string_v10(msg)
            print(f"🔄 Current mode: {current_mode}")
            if current_mode == mode:
                print(f"✅ Vehicle is now in {mode} mode")
                return True
    print(f"⚠️ Timeout: vehicle did not switch to {mode} within {timeout} seconds")
    return False

def disable_indoor_arm_checks(vehicle):
    print("Disabling all arming checks (NOT safe for outdoor flights!)")
    vehicle.param_set_send('ARMING_CHECK', 0)  # 0 disables all pre-arm checks
    time.sleep(1)

    # Also disable GPS_ARMING and compass usage explicitly
    vehicle.param_set_send('GPS_ARMING', 0)
    time.sleep(1)
    vehicle.param_set_send('COMPASS_USE', 1)
    time.sleep(1)



def enable_safety_checks(vehicle):
    print("Enabling all arming checks")
    vehicle.param_set_send('ARMING_CHECK', 65535)  # enable all pre-arm checks
    time.sleep(1)
    vehicle.param_set_send('GPS_ARMING', 1)
    time.sleep(1)
    vehicle.param_set_send('COMPASS_USE', 1)
    time.sleep(1)


def move_forward(vehicle, duration=2, forward_value=0):
    """
    Sends MANUAL_CONTROL messages to move rover forward.

    Args:
        vehicle: MAVLink connection
        duration: seconds to move forward
        forward_value: pitch value (range -1000 to 1000, positive = forward)
    """
    print(f"Moving forward with value {forward_value} for {duration} seconds...")
    start_time = time.time()

    while time.time() - start_time < duration:
        vehicle.mav.manual_control_send(
            vehicle.target_system,
            0,  # x (roll) - not used here
            forward_value,  # y (pitch) - forward
            0,  # z (throttle) - zero throttle here
            0,  # r (yaw) - no turn
            0  # buttons
        )
        time.sleep(0.1)

    # Stop the movement by sending zero pitch
    vehicle.mav.manual_control_send(
        vehicle.target_system,
        0, 0, 0, 0, 0
    )
    print("Movement stopped.")


def set_motor_pwm_duration(vehicle, motor_channel, pwm_value, duration=2.0):
    """
    Continuously override PWM on a specific motor channel for a given duration.
    motor_channel: channel number (1-based)
    pwm_value: PWM pulse width in microseconds (e.g. 1000-2000)
    duration: how long to hold the override (in seconds)
    """
    print(f"Overriding channel {motor_channel} to {pwm_value}µs for {duration} seconds")

    # Prepare the override array with all channels as 0 (no change)
    channels = [0] * 8
    channels[motor_channel - 1] = pwm_value

    start_time = time.time()
    while time.time() - start_time < duration:
        vehicle.mav.rc_channels_override_send(
            vehicle.target_system,
            vehicle.target_component,
            *channels
        )
        time.sleep(0.1)  # Send at 10 Hz

    # Stop override
    vehicle.mav.rc_channels_override_send(
        vehicle.target_system,
        vehicle.target_component,
        *([0]*8)  # Clear override
    )
    print("Override ended")



def set_speed(vehicle, speed_mps=1.0, duration=2):
    """
    Commands the vehicle to move forward at a given speed (in m/s) for a given duration (in seconds).
    Assumes vehicle is in GUIDED mode and already armed.
    """
    print(f"🚗 Moving forward at {speed_mps} m/s for {duration} seconds...")

    # Send velocity command in NED frame: (vx, vy, vz)
    # Positive vx = forward, vy = right, vz = down
    vehicle.mav.set_position_target_local_ned_send(
        0,  # time_boot_ms
        vehicle.target_system,
        vehicle.target_component,
        mavutil.mavlink.MAV_FRAME_BODY_OFFSET_NED,
        0b0000111111000111,  # Bitmask to ignore everything except velocity
        0, 0, 0,  # Position (ignored)
        speed_mps, 0, 0,  # Velocity (forward)
        0, 0, 0,  # Acceleration (ignored)
        0, 0  # Yaw, Yaw rate (ignored)
    )

    time.sleep(duration)

    # Stop the vehicle
    vehicle.mav.set_position_target_local_ned_send(
        0,
        vehicle.target_system,
        vehicle.target_component,
        mavutil.mavlink.MAV_FRAME_BODY_OFFSET_NED,
        0b0000111111000111,
        0, 0, 0,
        0, 0, 0,
        0, 0, 0,
        0, 0
    )
    print("🛑 Movement stopped.")


def get_distance_meters(lat1, lon1, lat2, lon2):
    """
    Returns distance in meters between two GPS coordinates.
    """
    R = 6371000.0  # radius of Earth in meters
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2.0)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2.0)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def go_to_location_guided(vehicle, lat, lon, alt=100):
    """
    Command the rover to go to a specific GPS coordinate (GUIDED mode) using MISSION_ITEM_INT.
    """
    vehicle.mav.mission_item_int_send(
        target_system=vehicle.target_system,
        target_component=vehicle.target_component,
        seq=0,                       # Sequence number (ignored in guided)
        frame=mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
        command=mavutil.mavlink.MAV_CMD_NAV_WAYPOINT,
        current=2,                    # 2 means "go to now in GUIDED mode"
        autocontinue=1,               # irrelevant for GUIDED, but required
        param1=0, param2=0, param3=0, param4=0,  # unused params
        x=int(lon*1e7),
        y=int(lat*1e7),
        z=alt                        # Altitude (ignored for rover)
    )
    print(f"🧭 Rover commanded to go to lat={lat:.7f}, lon={lon:.7f}, alt={alt}")


def send_waypoint(vehicle, seq, lat, lon, alt=0):
    """
    Sends a single waypoint to the vehicle mission list.

    Args:
        vehicle: MAVLink connection
        seq: sequence number of the waypoint (0-based)
        lat: latitude in decimal degrees
        lon: longitude in decimal degrees
        alt: altitude in meters (ignored for rover)
    """
    vehicle.waypoint_clear_all_send()
    wp = mavwp.MAVWPLoader()
    frame = mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT
    wp.add(mavutil.mavlink.MAVLink_mission_item_int_message(vehicle.target_system, vehicle.target_component,
                                                            seq,
                                                            frame,
                                                            mavutil.mavlink.MAV_CMD_NAV_WAYPOINT, 0, 0, 0, 0, 0, 0, lat,
                                                            lon, 0))
    vehicle.waypoint_count_send(wp.count())
    for i in range(wp.count()):
        msg = vehicle.recv_match(type=["MISSION_REQUEST"], blocking=True)
    vehicle.mav.send(wp.wp(msg.seq))
    print("Sending waypoints {0}".format(msg.seq))


def send_single_waypoint(vehicle, lat, lon, alt=0, radius=2):
    """
    Sends a single waypoint to the rover and ensures Mission Planner can read it.
    """
    # Clear all previous waypoints
    vehicle.waypoint_clear_all_send()
    time.sleep(1)

    # Set total number of waypoints = 1
    vehicle.waypoint_count_send(1)

    # Wait for vehicle to request waypoint 0
    start_time = time.time()
    while True:
        msg = vehicle.recv_match(type='MISSION_REQUEST', blocking=True, timeout=1)
        if msg:
            # Create mission item
            wp = mavutil.mavlink.MAVLink_mission_item_int_message(
                vehicle.target_system,
                vehicle.target_component,
                seq=0,  # first (and only) waypoint
                frame=mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT,
                command=mavutil.mavlink.MAV_CMD_NAV_WAYPOINT,
                current=1,      # current waypoint (first in mission)
                autocontinue=1, # automatically continue
                param1=0,       # hold time
                param2=radius,  # acceptance radius
                param3=0,       # pass through
                param4=0,       # yaw
                x=int(lon * 1e7),
                y=int(lat * 1e7),
                z=alt
            )
            vehicle.mav.send(wp)
            print(f"Waypoint sent: lat={lat}, lon={lon}, alt={alt}, radius={radius}m")
            break
        elif time.time() - start_time > 5:
            print("Vehicle did not request waypoint in time.")
            return False

    # Wait for MISSION_ACK
    start_time = time.time()
    while True:
        ack = vehicle.recv_match(type='MISSION_ACK', blocking=True, timeout=1)
        if ack:
            if ack.type == 0:  # MAV_MISSION_ACCEPTED
                print("✅ Waypoint acknowledged by vehicle.")
                # Mission Planner will see it now
                return True
            else:
                print(f"❌ Waypoint rejected with type {ack.type}")
                return False
        elif time.time() - start_time > 5:
            print("⚠️ No MISSION_ACK received.")
            return False





def read_lidar(vehicle, timeout=3):
    msg = vehicle.recv_match(type='DISTANCE_SENSOR', blocking=True, timeout=timeout)
    if msg:
        print(f"📏 LiDAR Distance: {msg.current_distance} cm "
              f"(min: {msg.min_distance}, max: {msg.max_distance}) "
              f"type: {msg.type}, orientation: {msg.orientation}")
        return msg.current_distance
    else:
        print("⚠️ No LiDAR data received.")
        return None


if __name__ == '__main__':
    try:
        #vehicle = connect_vehicle(port='COM7')
        vehicle = connect_vehicle(port='/dev/ttyACM0')
        set_mode(vehicle, mode="MANUAL")

        #print("📡 Checking GPS data once...")
        pos = get_gps_position(vehicle)
        status = get_gps_status(vehicle)
        #read_lidar(vehicle)

        if pos:
            lat, lon, alt = pos
            print(f"🌍 Position -> Lat: {lat:.7f}, Lon: {lon:.7f}, Alt: {alt:.1f} m")
        else:
            print("⚠️ No GPS position received")

        if status:
            print(f"🛰️ Fix: {status['fix_name']} ({status['fix_type']}), "
                  f"Satellites: {status['satellites_visible']}, "
                  f"EPH: {status['eph']} m, EPV: {status['epv']} m")
        else:
            print("⚠️ No GPS status received")

        print_heading(vehicle)
        disable_indoor_arm_checks(vehicle)

        #if not arm_vehicle(vehicle):
            #print("Exiting because vehicle could not be armed.")
            #sys.exit(1)

        print("🟢 Vehicle armed, standby...")
        time.sleep(1)
        #disarm_vehicle(vehicle)
        #set_mode(vehicle,"AUTO")
        arm_vehicle(vehicle)
        #time.sleep(30)
        #print("Moving...")
        #target_lat = 41.27000
        #target_lon = 1.200000
        #move_forward(vehicle, duration=2)
        #set_motor_pwm_duration(vehicle,1, 1500)
        #set_motor_pwm_duration(vehicle,1, 2000)
        #set_motor_pwm_duration(vehicle,1, 1000)
        #status = get_gps_status(vehicle)



        disarm_vehicle(vehicle)
        print("🔴 Vehicle disarmed.")

        enable_safety_checks(vehicle)
        print("✅ Safety checks re-enabled. Program finished.")

    except KeyboardInterrupt:
        print("\n⛔ Program interrupted by user.")
        disarm_vehicle(vehicle)
        enable_safety_checks(vehicle)
    except RuntimeError as e:
        print(f"❌ Critical error: {e}")
