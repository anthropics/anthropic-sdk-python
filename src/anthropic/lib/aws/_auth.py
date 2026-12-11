from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import httpx2

from ..._utils import lru_cache
from ..._exceptions import CredentialsError, APIConnectionError

if TYPE_CHECKING:
    import boto3


@lru_cache(maxsize=512)
def _get_session(
    *,
    aws_access_key: str | None,
    aws_secret_key: str | None,
    aws_session_token: str | None,
    region: str | None,
    profile: str | None,
) -> boto3.Session:
    import boto3

    return boto3.Session(
        profile_name=profile,
        region_name=region,
        aws_access_key_id=aws_access_key,
        aws_secret_access_key=aws_secret_key,
        aws_session_token=aws_session_token,
    )


def get_auth_headers(
    *,
    method: str,
    url: str,
    headers: httpx2.Headers,
    aws_access_key: str | None,
    aws_secret_key: str | None,
    aws_session_token: str | None,
    region: str | None,
    profile: str | None,
    data: str | bytes | None,
    service_name: str,
) -> dict[str, str]:
    from botocore.auth import SigV4Auth
    from botocore.awsrequest import AWSRequest
    from botocore.exceptions import BotoCoreError, ConnectionError as BotoConnectionError, HTTPClientError

    session = _get_session(
        profile=profile,
        region=region,
        aws_access_key=aws_access_key,
        aws_secret_key=aws_secret_key,
        aws_session_token=aws_session_token,
    )

    # The connection header may be stripped by a proxy somewhere, so the receiver
    # of this message may not see this header, so we remove it from the set of headers
    # that are signed.
    new_headers = {k: v for k, v in dict(headers).items() if k.lower() != "connection"}

    request = AWSRequest(method=method.upper(), url=url, headers=new_headers, data=data)
    handled = sys.exc_info()[1]
    try:
        credentials = session.get_credentials()
        if not credentials:
            raise CredentialsError("Could not resolve AWS credentials from session")

        signer = SigV4Auth(credentials.get_frozen_credentials(), service_name, session.region_name)
        signer.add_auth(request)
    except BotoCoreError as err:
        # `botocore` wraps the error of a credentials endpoint without `from`, so only `__context__` leads to it.
        # It also leads to `handled`, which has nothing to do with this call.
        current: BaseException | None = err
        while current is not None and current is not handled:
            if isinstance(current, (BotoConnectionError, HTTPClientError)):
                # The text of `err` can quote the URL of the credentials endpoint.
                raise APIConnectionError(
                    message="Could not get AWS credentials", request=httpx2.Request(method, url)
                ) from err
            current = current.__cause__ or current.__context__

        raise

    prepped = request.prepare()

    return {key: value for key, value in dict(prepped.headers).items() if value is not None}
