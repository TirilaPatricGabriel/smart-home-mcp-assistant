import json

import pytest
from fake_llm import FakeLLM, reply, tool_call

from smart_home_mcp.tools import list_devices, turn_on


@pytest.mark.parametrize(
    ("tool", "arguments", "field", "expected"),
    [
        ("turn_on", {"device_id": "light.kitchen"}, "state", "on"),
        ("turn_off", {"device_id": "light.living_room"}, "state", "off"),
        ("set_brightness", {"device_id": "light.kitchen", "brightness": 40}, "brightness", 40),
        ("set_light_color", {"device_id": "light.kitchen", "color": "red"}, "color", "red"),
        ("set_temperature", {"device_id": "climate.living_room", "temperature": 23},
         "temperature", 23),
        ("lock_door", {"device_id": "lock.back_door"}, "state", "locked"),
        ("unlock_door", {"device_id": "lock.front_door"}, "state", "unlocked"),
        ("open_cover", {"device_id": "cover.garage"}, "state", "open"),
        ("close_cover", {"device_id": "cover.living_room"}, "state", "closed"),
        ("get_device_state", {"device_id": "lock.front_door"}, "state", "locked"),
        ("check_presence", {}, "someone_home", True),
    ],
)  # fmt: skip
def test_tool(ask, log, tool, arguments, field, expected):
    llm = FakeLLM(tool_call(tool, **arguments), reply("done"))

    ask(llm)

    result = llm.requests[1]["messages"][-1]["content"][0]
    assert json.loads(result["content"])[field] == expected


def test_turning_on_a_dark_light_makes_it_bright(house):
    assert turn_on.handle(house, "light.kitchen")["brightness"] == 100


def test_list_devices_by_room(house):
    devices = list_devices.handle(house, room="bedroom")["devices"]
    assert [d["id"] for d in devices] == ["light.bedroom", "fan.bedroom"]


def test_wrong_device_type_fails(house):
    with pytest.raises(ValueError, match="expected"):
        house.device("light.kitchen", "lock")


def test_unknown_device_fails(house):
    with pytest.raises(ValueError, match="unknown"):
        house.device("Front Door")
