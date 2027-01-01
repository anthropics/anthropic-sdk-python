fix(tools): keep a cancelled future in a session tool from ending the session runner

When a tool awaits an independently cancelled future, `SessionToolRunner` now posts a tool error and continues with queued calls.
