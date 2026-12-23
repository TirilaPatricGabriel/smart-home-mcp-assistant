"""Read the current state of one device."""


def handle(house, device_id):
    return house.device(device_id)
