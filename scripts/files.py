"""Shared exclusive creation and explicit atomic replacement for UTF-8 outputs."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def save(path, text, force=False, inputs=()):
    path = Path(path)
    if any(path.resolve() == Path(p).resolve() for p in inputs):
        raise ValueError("拒绝覆盖输入文件")
    if not force:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(text)
        return
    if path.is_symlink():
        raise ValueError("拒绝覆盖符号链接")
    with NamedTemporaryFile(
        dir=path.parent, mode="w", delete=False, encoding="utf-8"
    ) as tmp:
        tmp.write(text)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
