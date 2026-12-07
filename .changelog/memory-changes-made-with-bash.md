fix(environments): report memory files that are not saved after `bash`

After a `bash` command, the environment worker uploads the memory files that changed and waits at most 5 seconds for that. The result of the call then ends with a list of the memory files that are not saved, with the reason for each. A file is listed again only if it or its reason changes.
