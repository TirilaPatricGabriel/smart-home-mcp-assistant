"""List the devices in the house, optionally only those in one room."""


def handle(house, room=None):
    devices = [d for d in house.devices if room is None or d["room"] == room]
    return {"devices": devices}
