fix(credentials): match the loopback host exactly in the token endpoint https check

A plain `http://` base URL is allowed for the token exchange only when its host is exactly `localhost`, `127.0.0.1` or `::1`. A URL that only starts that way, such as `http://localhost.example.com` or `http://localhost@example.com`, used to be accepted and now raises `CredentialsError`, so use `https://` for any other host. A loopback URL with a username, such as `http://user@localhost:8080`, used to be refused and is now accepted.
