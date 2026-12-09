from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsRetryStatusExhausted"]


class BetaManagedAgentsRetryStatusExhausted(BaseModel):
    """This turn is dead; queued inputs are flushed and the session returns to idle.

    Client may send a new prompt. If the session has `async_tools` enabled, it can stay `running` with no time limit. The client can send a new prompt before it goes idle, which can end open tool calls. It can also go idle with `requires_action` if a tool call still waits on the client.
    """

    type: Literal["exhausted"]
