from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsS3MountSkillParams"]


class BetaManagedAgentsS3MountSkillParams(TypedDict, total=False):
    """An S3 folder that contains skills.

    It is mounted read-only at `mount_path` each time the session's sandbox starts. S3 folders and files must be turned on for your account (ask your AWS contact), or any request that names this entry fails with a 400 error. The session's `environment_id` must name an AgentCore Runtime on platform version V2, or an endpoint of one, and that runtime's image must be able to mount S3 folders (the Claude Managed Agents for Amazon Bedrock guide shows how to build one). Otherwise the create-session request fails with a 400 error, or every start of the sandbox fails with `s3_mount_error`. The session's agent must have the `read` tool enabled. The runtime's execution role must be able to list and read the folder. That role is not the one in `execution_identity`.
    """

    mount_path: Required[str]
    """
    Where the folder is mounted in the sandbox: a path under `/mnt/` of letters,
    digits, `.`, `_`, `-` and `/`, with no empty, "." or ".." segment and no
    trailing `/`. Up to 1024 characters, and up to 255 characters in each segment. A
    segment is the text between two `/`, or the text after the last `/`. Not
    `/mnt/workspace`, `/mnt/memory`, or anything under either.
    """

    region: Required[str]
    """AWS Region of the bucket, such as `us-east-1`."""

    s3_uri: Required[str]
    """The S3 folder, as `s3://bucket/folder/` with one or more folder names.

    Up to 1024 characters, with any `{session_id}` filled in. The bucket must be a
    general purpose bucket. Use the bucket's name, not an access point alias. A
    folder name can be the template variable `{session_id}`. Send those characters
    as written: the service replaces them with each session's own ID when that
    session is created.
    """

    type: Required[Literal["s3_mount"]]
