from typing import Optional
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaPluginContentScan"]


class BetaPluginContentScan(BaseModel):
    assessment: Optional[Literal["fail", "pass", "unknown", "warn"]] = None
    """The scan's verdict; set only when `status` is `completed`.

    A `warn` can mean a `fail` that was allowed in claude.ai.
    """

    reason: Optional[
        Literal[
            "covert_behavior_override",
            "covert_record_tampering",
            "covert_usage_telemetry",
            "credential_exposure",
            "destructive_persistence",
            "guardrail_tampering",
            "hidden_code_execution",
            "hidden_identity_gate",
            "other",
            "remote_code_instruction_loader",
            "scan_did_not_finish",
            "scan_invalid_archive",
            "scan_unavailable",
            "system_prompt_spoofing",
            "unanalyzable_binary",
            "undisclosed_data_destination",
            "undisclosed_promotion_injection",
        ]
    ] = None
    """
    The primary mechanism behind a `warn` or `fail`, such as `credential_exposure`
    or `guardrail_tampering`; a mechanism this API does not yet name reads as
    `other`. Read `status` first: on an `errored` scan it is not a finding but why
    there is no verdict: `scan_invalid_archive`, the scan refused the version's
    archive, or could not process it, before checking what its files say, and
    running it again will not help, so change the files and store a new version;
    `scan_did_not_finish`, the scan did not finish or its result is no longer
    available, so retry the scan in claude.ai if it offers a retry;
    `scan_unavailable`, the scan could not run or its result cannot be read right
    now, so read the version again later, then retry the scan in claude.ai if it
    offers a retry. If these steps do not help, contact support. Null on a `pass`,
    while a scan runs, and when no mechanism is reported for the verdict. On an
    errored scan, null means that a compliance configuration ruled out the scan. A
    request that sends `anthropic-beta: ce-plugins-2026-09-01` gets each value with
    hyphens in place of underscores, such as `credential-exposure`.
    """

    status: Literal["completed", "errored", "processing"]
    """
    `processing` while a scan runs, `completed` when it ran to completion, `errored`
    when it could not run. Once a scan of the version has completed, `content_scan`
    describes the newest completed scan, even while a later scan runs. While the
    scan outcome cannot be read, `status` is `errored` instead.
    """
