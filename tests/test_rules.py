from smart_home_mcp import rules


def test_oven_needs_someone_home(house):
    house.someone_home = False
    assert rules.check(house, "turn_on", {"device_id": "oven.kitchen"})


def test_lights_can_be_turned_on_when_away(house):
    house.someone_home = False
    assert rules.check(house, "turn_on", {"device_id": "light.kitchen"}) is None


def test_no_unlocking_when_away(house):
    house.someone_home = False
    assert rules.check(house, "unlock_door", {"device_id": "lock.front_door"})


def test_temperature_limits(house):
    assert rules.check(house, "set_temperature", {"temperature": 40})
    assert rules.check(house, "set_temperature", {"temperature": 22}) is None
