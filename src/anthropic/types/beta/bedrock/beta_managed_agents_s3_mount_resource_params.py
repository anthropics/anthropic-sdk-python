from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsS3MountResourceParams"]


class BetaManagedAgentsS3MountResourceParams(TypedDict, total=False):
    """An S3 folder to mount into the session's sandbox.

    It is mounted each time the sandbox starts. S3 folders and files must be turned on for your account (ask your AWS contact), or the create-session request fails with a 400 error. The session's `environment_id` must name an AgentCore Runtime on platform version V2, or an endpoint of one, and that runtime's image must be able to mount S3 folders (the Claude Managed Agents for Amazon Bedrock guide shows how to build one). Otherwise the create-session request fails with a 400 error, or every start of the sandbox fails with `s3_mount_error`. The session's agent must have the `read` tool enabled.
    """

    mount_as: Required[Literal["read_write", "read_only"]]
    """The mode the folder is mounted in each time the sandbox starts.

    Required, so no folder starts writable unless you ask for it. In a `read_write`
    folder a tool can create, replace and delete files, but cannot append to or
    rename them. A save that appends, renames or changes a file in place fails and
    can leave the file empty, so a tool should build the file elsewhere and copy it
    in.

    This is only the starting mode. Code in the sandbox may be able to mount the
    folder again in the other mode, and can call S3 directly as the execution role
    of the sandbox that `environment_id` names. That role is not the one in
    `execution_identity`. To keep a folder read-only, give the sandbox's execution
    role no write access to it.

    In either mode, the sandbox's execution role must be able to list and read the
    folder. A folder that it can write but not read can mount while it is empty, and
    then fail at every start with `s3_access_denied_error` once it holds a file.
    """

    mount_path: Required[str]
    """
    Where the folder is mounted in the sandbox: a path under `/mnt/` of letters,
    digits, `.`, `_`, `-` and `/`, with no empty, "." or ".." segment and no
    trailing `/`. Up to 1024 characters, and up to 255 characters in each segment. A
    segment is the text between two `/`, or the text after the last `/`. Not
    `/mnt/workspace` or anything under it.
    """

    region: Required[str]
    """AWS Region of the bucket, such as `us-east-1`."""

    s3_uri: Required[str]
    """The S3 folder, as `s3://bucket/folder/` with one or more folder names.

    Up to 1024 characters, with any `{session_id}` filled in. The bucket must be a
    general purpose bucket. Use the bucket's name, not an access point alias. A
    folder name can be the template variable `{session_id}`. Send those characters
    as written: the service replaces them with the session's ID when the session is
    created.
    """

    type: Required[Literal["s3_mount"]]

    description: Optional[str]
    """What the folder holds. Given to the model as context. Up to 1024 characters."""

    instructions: Optional[str]
    """How the agent should use the folder.

    Given to the model as context. Up to 4096 characters.
    """

    is_output: Optional[bool]
    """Whether the agent writes finished work here.

    If true, the model is told to put finished work there. Defaults to false, which
    null also selects. Needs `mount_as` to be `read_write`.
    """
