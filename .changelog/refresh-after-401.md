fix(credentials): refresh after a 401 even if a hook changes the Authorization header

A 401 now also drops the cached token when `max_retries=0`, so the next call refreshes it.
