"""Set the color of a light."""


def handle(house, device_id, color):
    device = house.device(device_id, "light")
    device["state"] = "on"
    device["color"] = color
    return device
