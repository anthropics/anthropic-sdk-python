refactor(credentials): read credential and config files through the internal file system module

A profile name may now contain any character that a file name may, such as a leading dot, and a credentials or config file may be a symlink to any place. A credentials or config file is now refused if it belongs to another user who is not root, and so is an `active_config` that other users can change. A credentials file that cannot be written raises `CredentialsError`. The errors for a file that cannot be read no longer have an `OSError` as their cause.
