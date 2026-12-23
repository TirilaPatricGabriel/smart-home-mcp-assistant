"""Turn off a light, fan, switch or oven."""


def handle(house, device_id):
    device = house.device(device_id, "light", "fan", "switch", "oven")
    device["state"] = "off"
    return device
