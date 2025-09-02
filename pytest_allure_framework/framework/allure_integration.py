from __future__ import annotations
import os
from contextlib import contextmanager

try:
    import allure
except Exception:
    class _AllureShim:
        def attach(self, body, name=None, attachment_type=None, extension=None):
            return None
        def step(self, title):
            class _Noop:
                def __enter__(self): return self
                def __exit__(self, exc_type, exc, tb): return False
            return _Noop()
        class attachment_type:
            TEXT = None
            HTML = None
    allure = _AllureShim()  # type: ignore

class AllureManager:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled and hasattr(allure, 'attach')

    def attach_text(self, name: str, content: str) -> None:
        if self.enabled:
            allure.attach(content, name=name, attachment_type=getattr(allure.attachment_type, 'TEXT', None))

    def attach_html(self, name: str, content: str) -> None:
        if self.enabled:
            allure.attach(content, name=name, attachment_type=getattr(allure.attachment_type, 'HTML', None))

    def attach_file(self, path: str, name: str = None) -> None:
        if not os.path.exists(path) or not self.enabled:
            return
        name = name or os.path.basename(path)
        try:
            with open(path, 'rb') as f:
                data = f.read()
            ext = os.path.splitext(path)[1].lstrip('.') or None
            allure.attach(data, name=name, attachment_type=None, extension=ext)
        except Exception:
            # Ignore attach issues to prevent test failures
            pass

    @contextmanager
    def step(self, title: str):
        if self.enabled and hasattr(allure, 'step'):
            with allure.step(title):
                yield
        else:
            yield
