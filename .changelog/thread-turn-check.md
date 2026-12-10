perf(threads): spend less time checking `system` and `tools` on each turn

An object that reports `dict` as its class without being one, such as a wrapping or lazy proxy, is now compared as a mapping, so an equal one passed on a later turn continues the thread instead of being refused.
