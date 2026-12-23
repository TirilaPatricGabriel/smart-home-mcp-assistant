"""The house."""

import json
from pathlib import Path


class House:
    def __init__(self, data: dict):
        self.someone_home: bool = data["someone_home"]
        self.devices: list[dict] = data["devices"]

    @classmethod
    def load(cls, path: Path) -> "House":
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def device(self, device_id: str, *types: str) -> dict:
        """Find a device by id and check it is one of the expected types."""
        for device in self.devices:
            if device["id"] == device_id:
                if types and device["type"] not in types:
                    raise ValueError(f"{device_id} is a {device['type']}, expected: {types}")
                return device
        raise ValueError(f"unknown device id: {device_id}")
