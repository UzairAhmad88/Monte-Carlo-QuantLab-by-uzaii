"""Zero-dependency shutdown hook registry so ``api.main`` stays decoupled from ``api.db``."""

import threading
from collections.abc import Callable

_lock = threading.Lock()
_shutdown_hooks: list[Callable[[], None]] = []


def register_shutdown_hook(hook: Callable[[], None]) -> None:
    """Register a cleanup callback once (idempotent by identity)."""
    with _lock:
        if hook not in _shutdown_hooks:
            _shutdown_hooks.append(hook)


def run_shutdown_hooks() -> None:
    """Execute registered shutdown callbacks in LIFO order."""
    with _lock:
        hooks = list(reversed(_shutdown_hooks))
    for hook in hooks:
        hook()
