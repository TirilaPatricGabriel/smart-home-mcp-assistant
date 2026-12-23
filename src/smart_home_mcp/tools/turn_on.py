"""Turn on a light, fan, switch or oven."""


def handle(house, device_id):
    device = house.device(device_id, "light", "fan", "switch", "oven")
    device["state"] = "on"
    if device.get("brightness") == 0:
        device["brightness"] = 100
    return device
