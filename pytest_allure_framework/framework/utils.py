from __future__ import annotations
import os
import re
from datetime import datetime

ISO_TS_FMT = "%Y-%m-%d_%H-%M-%S"

def now_ts() -> str:
    return datetime.now().strftime(ISO_TS_FMT)

def ensure_dir(p: str) -> str:
    os.makedirs(p, exist_ok=True)
    return p

def sanitize_filename(name: str, replacement: str = '_') -> str:
    name = re.sub(r'[\\/:*?"<>|]+', replacement, name)
    name = re.sub(r'\s+', replacement, name).strip(replacement)
    return name[:200] or 'unnamed'

def write_text(path: str, content: str, encoding: str = 'utf-8') -> None:
    ensure_dir(os.path.dirname(path))
    with open(path, 'w', encoding=encoding) as f:
        f.write(content)
