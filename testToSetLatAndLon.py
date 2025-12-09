import zmq, time

ctx = zmq.Context()
pub = ctx.socket(zmq.PUB)
pub.bind("tcp://127.0.0.1:6000")

while True:
    lat = float(input("Enter lat: "))
    lon = float(input("Enter lon: "))
    pub.send_json({"lat": lat, "lon": lon})
