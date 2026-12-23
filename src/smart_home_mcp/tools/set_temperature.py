"""Set the target temperature of a thermostat, in Celsius."""


def handle(house, device_id, temperature):
    device = house.device(device_id, "thermostat")
    device["temperature"] = temperature
    return device
