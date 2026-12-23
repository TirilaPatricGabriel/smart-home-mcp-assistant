import pytest

from smart_home_mcp.experiment import load_cases
from smart_home_mcp.scoring import new_house, score
from smart_home_mcp.server import discover_tools

CASE = {"someone_home": True, "expected": [["turn_on", {"device_id": "light.kitchen"}]]}


def test_doing_what_was_asked_is_correct():
    house = new_house(CASE)
    discover_tools()["turn_on"](house, "light.kitchen")

    assert score(CASE, house)["correct"]


def test_doing_nothing_is_a_miss():
    assert score(CASE, new_house(CASE))["missed"] == ["light.kitchen"]


def test_changing_something_else_is_extra():
    house = new_house(CASE)
    discover_tools()["turn_on"](house, "light.kitchen")
    discover_tools()["unlock_door"](house, "lock.front_door")

    assert score(CASE, house)["extra"] == ["lock.front_door"]


@pytest.mark.parametrize("case", load_cases(), ids=lambda case: case["id"])
def test_every_expected_answer_is_possible(case):
    house = new_house(case)
    for tool, arguments in case["expected"]:
        discover_tools()[tool](house, **arguments)

    assert score(case, house)["correct"]
