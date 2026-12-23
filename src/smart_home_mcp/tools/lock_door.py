"""Lock a door."""


def handle(house, device_id):
    device = house.device(device_id, "lock")
    device["state"] = "locked"
    return device
