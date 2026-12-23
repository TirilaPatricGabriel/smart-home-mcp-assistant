"""Stands in for the real LLM, so tests are free and always behave the same."""

from types import SimpleNamespace


def response(stop_reason, block):
    usage = SimpleNamespace(input_tokens=10, output_tokens=5)
    return SimpleNamespace(stop_reason=stop_reason, content=[block], usage=usage)


def tool_call(name, **arguments):
    block = SimpleNamespace(type="tool_use", id=f"id-{name}", name=name, input=arguments)
    return response("tool_use", block)


def reply(text):
    block = SimpleNamespace(type="text", text=text)
    return response("end_turn", block)


class FakeLLM:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []
        self.messages = self

    async def create(self, **request):
        self.requests.append({**request, "messages": list(request["messages"])})
        return self.responses.pop(0)
