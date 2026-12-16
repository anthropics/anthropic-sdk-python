fix(tools): run ripgrep in the grep tool with a time limit and without the process's environment

`rg` is stopped after 60 seconds. It gets only the locale, `TZ` and `TMPDIR` from the environment. On Windows, `grep` always uses its built-in search.
