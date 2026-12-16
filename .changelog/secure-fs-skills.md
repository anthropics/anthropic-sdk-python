fix(tools): keep the installation of skills inside the working directory

A skill must be a zip archive that unpacks to at most 1 GiB and 10,000 files and directories, and its name must be one file name. The installed files are now readable only by their owner. A `skills` directory that is an absolute symlink, or leads out of the working directory, is refused.
