perf(structured outputs): stop building a message class for each thread and after garbage collection

`parse()`, the tool runner and message threads now return `ParsedMessage` or `ParsedBetaMessage` itself, as `stream()` does, not a generated subclass named `ParsedMessage[TypeVar]`. The same holds for `ParsedTextBlock` and `ParsedBetaTextBlock`. So `repr()` no longer shows `[TypeVar]`, and these messages can be pickled.
