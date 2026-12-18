from typing import List
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsSessionRequiresAction"]


class BetaManagedAgentsSessionRequiresAction(BaseModel):
    """
    The agent is idle waiting on one or more blocking user-input events (tool confirmation, custom tool result, etc.). Resolving all of them transitions the session back to running. If the session has `async_tools` enabled, it can also go back to running after some of them are resolved, after an accepted `user.message`, or with no input from the client.
    """

    event_ids: List[str]
    """The ids of events the agent is blocked on.

    Resolving fewer than all re-emits `session.status_idle` with the remainder. If
    the session has `async_tools` enabled, it can go to `running` first, and the
    next idle event can list other ids. Several idle events can list the same id, so
    execute each call only once.
    """

    type: Literal["requires_action"]
