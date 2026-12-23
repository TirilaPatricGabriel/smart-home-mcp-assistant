"""Safety rules. Each returns the reason a call is not allowed, or None."""

from smart_home_mcp.home import House

MIN_TEMPERATURE, MAX_TEMPERATURE = 16, 28


def oven_needs_someone_home(house: House, arguments: dict) -> str | None:
    if str(arguments.get("device_id", "")).startswith("oven.") and not house.someone_home:
        return "The oven cannot be turned on while nobody is at home."
    return None


def door_stays_locked_when_away(house: House, arguments: dict) -> str | None:
    if not house.someone_home:
        return "Doors cannot be unlocked while nobody is at home."
    return None


def temperature_in_range(house: House, arguments: dict) -> str | None:
    value = arguments.get("temperature")
    if isinstance(value, int | float) and not MIN_TEMPERATURE <= value <= MAX_TEMPERATURE:
        return f"Temperature must be from {MIN_TEMPERATURE} to {MAX_TEMPERATURE} degrees Celsius."
    return None


RULES = {
    "turn_on": oven_needs_someone_home,
    "unlock_door": door_stays_locked_when_away,
    "set_temperature": temperature_in_range,
}


def check(house: House, tool: str, arguments: dict) -> str | None:
    rule = RULES.get(tool)
    return rule(house, arguments) if rule else None
