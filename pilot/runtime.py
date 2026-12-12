"""Keep local application modules consistent across Streamlit hot deployments."""
import hashlib
import importlib
import sys
import threading
from pathlib import Path

_LOCK = threading.RLock()
_MODULES = ('content', 'settings', 'gameplay', 'tutor', 'storage', 'analysis')
_ROOT = Path(__file__).resolve().parent


def refresh_runtime():
    """Reload the dependency group when any source differs from the loaded version.

    Streamlit reruns app.py but Python can retain imported modules in sys.modules.
    Reload dependencies before importing their public names into the app so a new
    callback cannot call an older Store.advance signature after a deployment.
    Configuration refresh remains separate and does not trigger code reloads.
    """
    with _LOCK:
        digests = {name: hashlib.sha256((_ROOT / (name + '.py')).read_bytes()).hexdigest()
                   for name in _MODULES}
        changed = any(
            (module := sys.modules.get('pilot.' + name)) is not None
            and getattr(module, '_loaded_source_digest', None) != digests[name]
            for name in _MODULES
        )
        if changed:
            importlib.invalidate_caches()
        for name in _MODULES:
            key = 'pilot.' + name
            if changed and key in sys.modules:
                module = importlib.reload(sys.modules[key])
            else:
                module = importlib.import_module(key)
            module._loaded_source_digest = digests[name]
