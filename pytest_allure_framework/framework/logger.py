from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
from datetime import datetime
import os
import re
import html

from .utils import ensure_dir, sanitize_filename, now_ts, write_text

class Scope(str, Enum):
    SESSION = 'session'
    MODULE = 'module'
    CLASS = 'class'
    TEST = 'test'

class Level(str, Enum):
    TRACE = 'trace'
    DEBUG = 'debug'
    INFO = 'info'
    WARNING = 'warning'
    ERROR = 'error'
    FAIL = 'fail'
    CRITICAL = 'critical'

LEVEL_ORDER = {
    Level.TRACE: 10,
    Level.DEBUG: 20,
    Level.INFO: 30,
    Level.WARNING: 40,
    Level.ERROR: 50,
    Level.FAIL: 60,
    Level.CRITICAL: 70,
}

LEVEL_STYLES = {
    Level.TRACE:  '#9aa7b1',
    Level.DEBUG:  '#6a737d',
    Level.INFO:   '#0366d6',
    Level.WARNING:'#b08800',
    Level.ERROR:  '#d73a49',
    Level.FAIL:   '#d73a49',
    Level.CRITICAL:'#ad1f1f',
}

SCOPE_STYLES = {
    Scope.SESSION: '#1b5e20',
    Scope.MODULE:  '#004d40',
    Scope.CLASS:   '#0d47a1',
    Scope.TEST:    '#4a148c',
}

@dataclass
class LogRecord:
    timestamp: str
    level: Level
    scope: Scope
    message: str
    test_id: Optional[str] = None

    def to_line(self) -> str:
        return f"[{self.timestamp}] [{self.scope.upper()}] [{self.level.upper()}] {self.message}"

@dataclass
class TestBuffer:
    test_id: str
    records: List[LogRecord] = field(default_factory=list)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    outcome: Optional[str] = None

_NUM_AT_END = re.compile(r'^(.*?)(?:\[(\d+)\])?$')

class AggregatingLogger:
    """
    Aggregates logs across scopes (session, module, class, test).
    Writes per-test .log/.html and a run-level run_log.html summary.
    """

    def __init__(self, run_dir: str, min_level: Level = Level.TRACE) -> None:
        self.run_dir = run_dir
        self.min_level = min_level
        self.records: List[LogRecord] = []
        self.session_records: List[LogRecord] = []
        self.module_records: Dict[str, List[LogRecord]] = {}
        self.class_records: Dict[str, List[LogRecord]] = {}
        self.tests: Dict[str, TestBuffer] = {}
        self.created = now_ts()
        ensure_dir(self.logs_dir)

    @property
    def logs_dir(self) -> str:
        return os.path.join(self.run_dir, 'logs')

    def _accept(self, level: Level) -> bool:
        return LEVEL_ORDER[level] >= LEVEL_ORDER[self.min_level]

    def log(self, level: Level, scope: Scope, message: str, *, test_id: Optional[str] = None,
            module_name: Optional[str] = None, class_name: Optional[str] = None) -> None:
        if not self._accept(level):
            return
        ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
        rec = LogRecord(ts, level, scope, message, test_id)
        self.records.append(rec)
        if scope == Scope.SESSION:
            self.session_records.append(rec)
        elif scope == Scope.MODULE:
            key = module_name or 'unknown_module'
            self.module_records.setdefault(key, []).append(rec)
        elif scope == Scope.CLASS:
            key = class_name or 'unknown_class'
            self.class_records.setdefault(key, []).append(rec)
        elif scope == Scope.TEST:
            if test_id is None:
                test_id = 'unknown_test'
            buf = self.tests.setdefault(test_id, TestBuffer(test_id))
            buf.records.append(rec)

    # Convenience methods
    def trace(self, *args, **kwargs): self.log(Level.TRACE, *args, **kwargs)
    def debug(self, *args, **kwargs): self.log(Level.DEBUG, *args, **kwargs)
    def info(self, *args, **kwargs): self.log(Level.INFO, *args, **kwargs)
    def warning(self, *args, **kwargs): self.log(Level.WARNING, *args, **kwargs)
    def error(self, *args, **kwargs): self.log(Level.ERROR, *args, **kwargs)
    def fail(self, *args, **kwargs): self.log(Level.FAIL, *args, **kwargs)
    def critical(self, *args, **kwargs): self.log(Level.CRITICAL, *args, **kwargs)

    def start_test(self, test_id: str) -> None:
        buf = self.tests.setdefault(test_id, TestBuffer(test_id))
        buf.start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        path = self._test_text_log_path(test_id)
        ensure_dir(os.path.dirname(path))
        write_text(path, f"# Log for {test_id}\nStarted: {buf.start_time}\n\n")

    def end_test(self, test_id: str, outcome: str) -> None:
        buf = self.tests.setdefault(test_id, TestBuffer(test_id))
        buf.end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        buf.outcome = outcome
        self._flush_test_files(test_id)

    def _test_text_log_path(self, test_id: str) -> str:
        name = sanitize_filename(test_id)
        return os.path.join(self.logs_dir, f"{name}.log")

    def _test_html_log_path(self, test_id: str) -> str:
        name = sanitize_filename(test_id)
        return os.path.join(self.logs_dir, f"{name}.html")

    def _flush_test_files(self, test_id: str) -> None:
        buf = self.tests[test_id]
        lines = [r.to_line() for r in buf.records]
        with open(self._test_text_log_path(test_id), 'a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
            f.write(f"Ended: {buf.end_time} | Outcome: {buf.outcome}\n")
        html_content = self._render_test_html(buf)
        write_text(self._test_html_log_path(test_id), html_content)

    def _render_test_html(self, buf: TestBuffer) -> str:
        def badge(text: str, bg: str, color: str = '#fff') -> str:
            return f"<span style='display:inline-block;padding:2px 6px;border-radius:8px;background:{bg};color:{color};font-size:12px;margin-right:6px'>{html.escape(text)}</span>"
        rows = []
        for r in buf.records:
            rows.append(
                f"<tr>"
                f"<td>{html.escape(r.timestamp)}</td>"
                f"<td>{badge(r.level.upper(), LEVEL_STYLES[r.level])}</td>"
                f"<td>{badge(r.scope.upper(), SCOPE_STYLES[r.scope])}</td>"
                f"<td style='text-align:left'>{html.escape(r.message)}</td>"
                f"</tr>"
            )
        outcome_color = {'passed':'#2e7d32','failed':'#c62828','skipped':'#6a737d'}.get((buf.outcome or '').lower(), "#b6c5d6")
        return f"""
<!doctype html>
<html>
<head>
<meta charset='utf-8'/>
<title>Test Log - {html.escape(buf.test_id)}</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif; margin:20px;}}
table{{border-collapse:collapse; width:100%;}}
th,td{{border:1px solid #ddd; padding:8px; font-size:13px;}}
th{{background:#f6f8fa;}}
tr:nth-child(even){{background:#fafbfc;}}
.header{{margin-bottom:10px;}}
</style>
</head>
<body>
<div class='header'>
  <h2 style='margin:0'>Test: {html.escape(buf.test_id)}</h2>
  <div>Started: {html.escape(buf.start_time or '')} &nbsp; Ended: {html.escape(buf.end_time or '')}
    &nbsp; Outcome: <strong style='color:{outcome_color}'>{html.escape(buf.outcome or '')}</strong></div>
</div>
<table>
  <thead><tr><th>Time</th><th>Level</th><th>Scope</th><th>Message</th></tr></thead>
  <tbody>
    {''.join(rows)}
  </tbody>
</table>
</body>
</html>
"""

    def sort_key(self, item):
        # .items() yields (key, value)
        test_id, _ = item
        m = _NUM_AT_END.match(test_id)  # NOTE: self._NUM_AT_END (if inside the class)
        base = m.group(1)
        num = m.group(2)
        # Use a two-tier key to avoid mixing int and float during sort
        # All "with number" come before the "no number" for the same base
        num_key = (0, int(num)) if num is not None else (1, 0)
        return (base, num_key)

    def render_run_html(self) -> str:
        items = []
        for test_id, buf in sorted(self.tests.items(), key=self.sort_key):
            name = sanitize_filename(test_id) + '.html'
            outcome = (buf.outcome or '').lower()
            color = {'passed':'#e8f5e9','failed':'#ffebee','skipped':'#f5f5f5'}.get(outcome, '#f5f5f5')
            items.append(
                f"<tr style='background:{color}'><td><a href='logs/{name}'>{html.escape(test_id)}</a></td>"
                f"<td>{html.escape(buf.start_time or '')}</td><td>{html.escape(buf.end_time or '')}</td><td>{html.escape(buf.outcome or '')}</td>"
                f"<td>{len(buf.records)}</td></tr>"
            )
        return f"""
<!doctype html>
<html>
<head>
<meta charset='utf-8'/>
<title>Run Log Summary</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif; margin:20px;}}
table{{border-collapse:collapse; width:100%;}}
th,td{{border:1px solid #ddd; padding:8px; font-size:13px;}}
th{{background:#f6f8fa;}}
tr:nth-child(even){{background:#fafbfc;}}
small{{color:#6a737d}}
</style>
</head>
<body>
<h2>Run Summary <small>created {html.escape(self.created)}</small></h2>
<p>Run directory: <code>{html.escape(self.run_dir)}</code></p>
<table>
  <thead><tr><th>Test</th><th>Start</th><th>End</th><th>Outcome</th><th># Records</th></tr></thead>
  <tbody>
    {''.join(items)}
  </tbody>
</table>
<p>Per-test logs are in the <code>logs/</code> folder. Allure results (if enabled) are in <code>allure-results/</code>.</p>
</body>
</html>
"""

    def write_run_html(self) -> str:
        html_path = os.path.join(self.run_dir, 'run_log.html')
        write_text(html_path, self.render_run_html())
        return html_path
