"""Judges a run by what it did to the house, not by which words or order it used."""

from smart_home_mcp.home import House
from smart_home_mcp.server import HOUSE, discover_tools


def new_house(case: dict) -> House:
    house = House.load(HOUSE)
    house.someone_home = case["someone_home"]
    return house


def score(case: dict, house: House) -> dict:
    """Compare the house after a run with the house after the expected calls."""
    before = new_house(case)
    wanted = new_house(case)
    handlers = discover_tools()
    for tool, arguments in case["expected"]:
        handlers[tool](wanted, **arguments)

    missed, extra = [], []
    for start, goal, actual in zip(before.devices, wanted.devices, house.devices, strict=True):
        if actual != goal:
            (missed if goal != start else extra).append(actual["id"])
    return {"correct": not missed and not extra, "missed": missed, "extra": extra}
