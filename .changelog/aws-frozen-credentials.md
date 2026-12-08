fix(aws): sign each request with one snapshot of the AWS credentials

`AnthropicBedrock`, `AnthropicBedrockMantle` and `AnthropicAWS` could sign a request with an access key, secret key and session token from different renewals of temporary AWS credentials, which AWS refuses with a 403. With an assumed role whose credentials last 15 minutes (`duration_seconds = 900`), every request failed this way.
