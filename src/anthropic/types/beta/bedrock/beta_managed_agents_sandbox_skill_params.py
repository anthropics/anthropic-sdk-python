from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_s3_mount_skill_params import BetaManagedAgentsS3MountSkillParams
from .beta_managed_agents_sandbox_path_skill_params import BetaManagedAgentsSandboxPathSkillParams

__all__ = ["BetaManagedAgentsSandboxSkillParams"]

BetaManagedAgentsSandboxSkillParams: TypeAlias = Union[
    BetaManagedAgentsSandboxPathSkillParams, BetaManagedAgentsS3MountSkillParams
]
"""A folder of skills for the session's sandbox.

If the folder holds a `SKILL.md` file, it is one skill. Otherwise, each direct subfolder that holds a `SKILL.md` file is a skill. The model gets a list of the skills only if the session's agent has the `bash` tool enabled. The service runs a fixed command in the sandbox to make the list, and it never asks the client to confirm that command. If the `bash` tool's permission policy is `auto`, the list can be missing. Only the settings on the session's agent count, and they apply to every agent in that agent's `multiagent` roster. The list can also be missing when the sandbox is slow to start, or when those settings change to allow it only after the session's first model request. Without the list of skills, the model gets only the folder's path, and it must find the skills itself.
"""
