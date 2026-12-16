fix(tools): keep the memory tool and the memory sync inside their folders

Both now refuse absolute symlinks and names with control or text-direction characters, and the errors of the memory tool for existing files and paths outside `/memories` have a new text. The memory tool also raises `ToolError` if its directory cannot be created. Memory files with a backslash in their name now sync.
