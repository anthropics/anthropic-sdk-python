"""Does what one case of `cases.json` says.

What the child got is read back from a file that it writes, because the module takes escape sequences and control
characters out of output.
"""

from __future__ import annotations

import os
import re
import json
from typing import Any
from pathlib import Path
from unittest.mock import patch
from collections.abc import Callable

from anthropic import _secure_process as S

LONG = 20.0  # ends a call that hangs, and measures nothing

trust = S.TrustedPath.trust
anywhere = S.Programs.not_inside([])


def plant(path: str, body: str, mode: int = 0o755) -> Any:
    """The tests build their programs, so these paths are no literals."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Path(path).write_text("#!/bin/sh\n" + body + "\n")
    os.chmod(path, mode)
    return path


class Box:
    """The tree that the cases are written for."""

    def __init__(self, base: str, tree: list[dict[str, Any]], shell: S.Session) -> None:
        self.base = base
        self.shell = shell  # prints what the marker cases say
        self.out = base + "/out"
        self.options: dict[str, Any] = {"cwd": trust(base), "timeout": LONG, "max_bytes": 1 << 20, "exits": {0: "ok"}}
        for entry in tree:
            if "dir" in entry:
                os.makedirs(os.path.join(base, entry["dir"]))
            elif "link" in entry:
                os.symlink(entry["to"], os.path.join(base, entry["link"]))
            else:
                plant(os.path.join(base, entry["file"]), entry["script"], 0o755 if entry["executable"] else 0o644)

    def written(self) -> list[str]:
        return Path(self.out).read_bytes().decode().split("\0")[:-1]


def refusal(error: S.SecureProcessError) -> str:
    if error.code != "invalid-argument":
        raise error
    return "refused"


def tag(strings: list[str], values: list[dict[str, Any]]) -> S.Args:
    template: Any = "{}".join(strings)
    given: list[Any] = [
        trust(part["path"]) if "path" in part else part.get("listAsValue", part.get("value")) for part in values
    ]
    return S.args(template, *given)


def build(parts: list[dict[str, Any]]) -> S.Args:
    """Parts stand apart, with one space between them."""
    strings = [""]
    for i, part in enumerate(parts):
        strings[-1] += (" " if i else "") + part.get("literal", part.get("attached", ""))
        if "literal" not in part:
            strings.append("")
    return tag(strings, [part for part in parts if "literal" not in part])


async def args_case(case: dict[str, Any], box: Box) -> Any:
    dump = {"value": 'out=$1; shift; for a; do printf "%s\\0" "$a"; done > "$out"'}
    out = {"path": box.out}
    try:
        if "parts" in case:
            built = build([{"literal": "-c"}, dump, {"literal": "sh"}, out, *case["parts"]])
        else:
            first, *rest = case["template"]
            built = tag(["-c ", " sh ", " " + first, *rest], [dump, out, *case["values"]])
    except S.SecureProcessError as error:
        return refusal(error)
    await S.run(await anywhere.at("/bin/sh"), built, **box.options)
    return box.written()


async def env_case(case: dict[str, Any], box: Box) -> Any:
    call = case["call"]
    with patch.dict(os.environ, case["host"], clear=True):
        # With no shell in between: a shell adds variables of its own.
        cp = await anywhere.at("/usr/bin/cp")
        argv = S.args("/proc/self/environ {}", trust(box.out))
        try:
            if call["kind"] == "run":
                await S.run(cp, argv, **box.options)
            else:
                exactly = call["kind"] == "exactly"
                env = S.Exactly(call["vars"]) if exactly else S.HostWithout(call["names"], call.get("add"))
                session = await S.Session.start(cp, argv, env=env, cwd=trust(box.base))
                try:
                    await session.exchange(lambda _: "", max_bytes=10, timeout=LONG)
                finally:
                    await session.close()
        except S.SecureProcessError as error:
            # closed: cp was done before the exchange began.
            if error.code not in ("unexpected-exit", "closed"):
                return refusal(error)
    return dict(line.split("=", 1) for line in box.written())


async def programs_case(case: dict[str, Any], box: Box) -> Any:
    programs = S.Programs.not_inside([trust(dir) for dir in case.get("notInside", [])])
    with patch.dict(os.environ, case["host"], clear=True):
        try:
            program = await (programs.find(case["find"]) if "find" in case else programs.at(case["at"]))
            if program is None:
                return "none"
            return vars(await S.run(program, build(case.get("parts", [])), **box.options)).get("stdout")
        except S.SecureProcessError as error:
            return error.code if error.code == "cannot-start" else refusal(error)


def octal(hex: str) -> str:
    return "".join(f"\\{byte:03o}" for byte in bytes.fromhex(hex))


async def clean_case(case: dict[str, Any], box: Box) -> Any:
    options = {**box.options, "max_bytes": case.get("maxBytes", 1 << 20)}
    result = await S.run(await anywhere.at("/bin/sh"), S.args("-c {}", f"printf '{octal(case['hex'])}'"), **options)
    return {"head": result.head} if isinstance(result, S.Truncated) else {"text": result.stdout}


def filled(text: str, markers: list[str]) -> str:
    """`markers`: the one of the call before, and then the one of this call."""

    def part(match: re.Match[str]) -> str:
        return markers[-1][int(match[1] or 0) : int(match[2] or len(markers[-1]))]

    return re.sub(r"\{MARK(?::(\d+):(\d+))?\}", part, text.replace("{PREVIOUS}", markers[0]))


async def marker_case(case: dict[str, Any], box: Box) -> tuple[Any, Any]:
    writes = [
        f"printf '{w if w.startswith('{') else octal(w)}'{to}"
        for stream, to in (("stdout", ""), ("stderr", " >&2"))
        for w in case[stream]
    ]
    markers: list[str] = []

    def ask(text: str) -> Callable[[str], str]:
        def input(marker: str) -> str:
            markers.append(marker)
            return filled(text, markers) + "\n"

        return input

    # The call before this one, so that there is a marker that no longer counts. It also takes in whatever followed the
    # marker's line in the case before.
    await box.shell.exchange(ask("echo {MARK}; echo {MARK} >&2"), max_bytes=10, timeout=LONG)
    text = ("; /bin/sleep 0.02; " if case.get("pause") else "; ").join(writes)
    answer = await box.shell.exchange(ask(text), max_bytes=case["maxBytes"], timeout=LONG)
    got = {name.replace("_head", "Head"): value for name, value in vars(answer).items()}
    got["truncated"] = isinstance(answer, S.TruncatedExchange)
    return got, json.loads(filled(json.dumps(case["answer"]), markers))


async def run_case(area: str, case: dict[str, Any], box: Box) -> tuple[Any, Any]:
    """What the module did, and what the table wants."""
    case = json.loads(json.dumps(case).replace("${BASE}", box.base))
    Path(box.out).unlink(missing_ok=True)
    if area == "args":
        return await args_case(case, box), "refused" if case.get("refused") else case["argv"]
    if area == "env":
        return await env_case(case, box), "refused" if case.get("refused") else case["sees"]
    if area == "programs":
        return await programs_case(case, box), "refused" if case.get("refused") else case.get(
            "answer", case.get("prints")
        )
    if area == "clean":
        return await clean_case(case, box), {name: case[name] for name in ("text", "head") if name in case}
    return await marker_case(case, box)
