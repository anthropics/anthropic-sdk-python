fix(tools): refuse a `replace_all` edit whose result is over the file size limit

This applies to a `replace_all` edit of two or more matches. The limit is `max_file_bytes`, 256 KiB by default, and the file is left unchanged.
