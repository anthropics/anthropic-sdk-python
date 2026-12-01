from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsS3ObjectResourceParams"]


class BetaManagedAgentsS3ObjectResourceParams(TypedDict, total=False):
    """One S3 object to copy into the session's sandbox.

    It is copied when the sandbox first starts, and again at a later start only if the copy is gone. To keep a changed file, have the agent save it in an `s3_mount` folder mounted `read_write`. An object can be up to 100 MB, and the objects of one session up to 250 MB in all, where 1 MB is 1,000,000 bytes. S3 folders and files must be turned on for your account (ask your AWS contact), or the create-session request fails with a 400 error. The session's `environment_id` must name an AgentCore Runtime on platform version V2, or an endpoint of one, and that runtime's image must be able to mount S3 folders (the Claude Managed Agents for Amazon Bedrock guide shows how to build one). Otherwise the create-session request fails with a 400 error, or every start of the sandbox fails with `s3_copy_error`. The session's agent must have the `read` tool enabled. The runtime's execution role must be able to read the object. That role is not the one in `execution_identity`.
    """

    mount_path: Required[str]
    """
    Full path of the copied file, its name included: a path under `/mnt/` of
    letters, digits, `.`, `_`, `-` and `/`, with no empty, "." or ".." segment and
    no trailing `/`. Up to 1024 characters, and up to 255 characters in each
    segment. A segment is the text between two `/`, or the text after the last `/`.
    Not `/mnt/workspace` itself; a path under it is accepted. The copy fails with
    `s3_copy_error` if the session's tools cannot write there, so use a path they
    can write to, such as one under `/mnt/workspace`. It fails with
    `mount_path_conflict_error` if the path is on storage shared between sessions.
    """

    region: Required[str]
    """AWS Region of the bucket, such as `us-east-1`."""

    s3_uri: Required[str]
    """
    The S3 object, as `s3://bucket/name` or `s3://bucket/folder/name`, with no
    trailing `/`. Up to 1024 bytes in total, with any `{session_id}` filled in, and
    up to 255 bytes in each name after the bucket. The bucket must be a general
    purpose bucket. Use the bucket's name, not an access point alias.

    Each folder name must begin with an ASCII letter or digit and hold only ASCII
    letters, digits, `.`, `_` and `-`.

    The object's own name can hold spaces and letters of any script, as in
    `Q3 report.xlsx`. It cannot hold a control character, a double quote, a
    backtick, a backslash, braces, square or angle brackets, or any of `#`, `$`,
    `%`, `*`, `?`, `^`, `|` and `~`. It cannot begin with `-`, begin or end with a
    space, or be `.` or `..`. Some invisible or unassigned characters also fail with
    a 400 error. Write the name as S3 stores it: a space stays a space, not `%20`.

    If the service does not support spaces or other such characters in the object's
    name, the request fails with a 400 error, and a retry does not help. Copy the
    object to a name that begins with an ASCII letter or digit and holds only ASCII
    letters, digits, `.`, `_` and `-`, and send that name.

    Any name after the bucket can be exactly the template variable `{session_id}`,
    with no other text in that name. Send those characters as written: the service
    replaces them with the session's ID when the session is created.
    """

    type: Required[Literal["s3_object"]]

    description: Optional[str]
    """What the file holds. Given to the model as context. Up to 1024 characters."""

    instructions: Optional[str]
    """How the agent should use the file.

    Given to the model as context. Up to 4096 characters.
    """
