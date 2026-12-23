"""Close blinds or a garage door."""


def handle(house, device_id):
    device = house.device(device_id, "cover")
    device["state"] = "closed"
    return device
