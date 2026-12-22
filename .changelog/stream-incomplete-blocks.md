feat(streaming): handle incomplete blocks and replayed output

The `content_block` of the beta `content_block_stop` event can now also be a `BetaIncompleteContentBlock`, which it is when a block was cut off with `resumption` enabled.
