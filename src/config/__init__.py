# Make the ``settings`` submodule readily available when ``src.config`` is imported.
# This allows ``import src.config as cfg`` and then ``cfg.settings``.
# It also ensures that ``importlib.reload(cfg.settings)`` works in tests.

from . import settings  # noqa: F401
