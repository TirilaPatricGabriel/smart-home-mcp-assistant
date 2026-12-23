"""Set how bright a light is, from 0 to 100."""


def handle(house, device_id, brightness):
    device = house.device(device_id, "light")
    device["state"] = "on" if brightness > 0 else "off"
    device["brightness"] = brightness
    return device
