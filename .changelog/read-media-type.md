fix(tools): detect image and PDF files by content in the agent toolset `read` tool

This applies to a file named `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp` or `.pdf`. If its first bytes are another of those formats, the block gets that format's media type. If they are none of those formats, `read` treats the file as text: it returns valid UTF-8, and gives the model an error for anything else, such as a truncated image, where it used to return a block.
