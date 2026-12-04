fix(environments): protect memory folders and read-only directories from paths with another spelling

On a disk that ignores letter case, the macOS default, a `write` to another spelling of a memory folder's `.anthropic-memory-store` file replaced it and stopped the memory sync. It now returns an error, as does a `write` or `edit` that spells the path of a memory folder, or of a directory in `read_only_roots`, in another way. A memory whose name is another spelling of `.anthropic-memory-store` is no longer synced.

If the disk fails to look up a memory folder or a directory in `read_only_roots`, for example because of its permissions, every `write` and `edit` now returns an error that names it.

`BetaLocalFilePolicy` now also refuses a `download_dir` that differs from a path in an upload root only in characters that HFS+, an older macOS file system, ignores.
