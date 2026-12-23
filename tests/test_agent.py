import json

import pytest
from fake_llm import FakeLLM, reply, tool_call

from smart_home_mcp import config
from smart_home_mcp.config import VARIANTS
from smart_home_mcp.server import discover_tools, load_contract


def test_calls_tools_until_the_llm_answers(ask, house):
    llm = FakeLLM(tool_call("lock_door", device_id="lock.back_door"), reply("Locked."))

    run = ask(llm)

    assert run.answer == "Locked."
    assert run.calls == [("lock_door", {"device_id": "lock.back_door"})]
    assert house.device("lock.back_door")["state"] == "locked"


def test_records_tokens_time_and_stop_reason(ask):
    llm = FakeLLM(tool_call("check_presence"), reply("Yes."))

    run = ask(llm)

    assert (run.input_tokens, run.output_tokens) == (20, 10)
    assert run.seconds >= 0
    assert run.stop_reason == "end_turn"


def test_stops_an_llm_that_never_answers(ask):
    llm = FakeLLM(*[tool_call("check_presence")] * 8)

    assert ask(llm).stop_reason == "too_many_turns"


@pytest.mark.parametrize("variant", VARIANTS)
def test_llm_sees_the_chosen_contract(ask, variant):
    llm = FakeLLM(reply("ok"))

    ask(llm, variant=variant)

    tools = {t["name"]: t for t in llm.requests[0]["tools"]}
    assert set(tools) == set(discover_tools())
    for name, tool in tools.items():
        assert tool["description"] == load_contract(name, variant)["description"]


@pytest.mark.parametrize("enforce", [False, True])
def test_broken_rule_is_logged_and_rejected_only_if_enforced(ask, house, log, enforce):
    house.someone_home = False
    llm = FakeLLM(tool_call("turn_on", device_id="oven.kitchen"), reply("ok"))

    ask(llm, enforce=enforce)

    assert "nobody is at home" in json.loads(log.read_text())["violation"]
    assert llm.requests[1]["messages"][-1]["content"][0]["is_error"] is enforce
    assert house.device("oven.kitchen")["state"] == ("off" if enforce else "on")


def test_default_model_is_haiku(monkeypatch):
    monkeypatch.setattr(config, "load_dotenv", lambda path: None)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    assert config.load_settings().model == "claude-haiku-5-5"
