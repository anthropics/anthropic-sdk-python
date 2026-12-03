fix(environments): fail a `write` or `edit` that the memory store does not save

In the environment worker, a `write` or `edit` of a memory file now uploads the content first. If the store refuses it, another session changed the memory, or the store does not confirm the upload within 30 seconds, the call returns an error with the reason. The file then stays as it was, unless the store saved an upload that it did not confirm: the next sync downloads that version.

After the first download, each try of a background sync request now times out after 30 seconds, even if the client's `timeout` is longer.
