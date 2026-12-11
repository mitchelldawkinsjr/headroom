"""Importing this registers every effect. One module per category; the module name is the category --list shows."""
from . import camera, looks, backdrop, cards, widgets, stickers, longform, text  # noqa: F401

# Optional private effects, not part of the public pack: put fx_private.py next to scripts/fx.py,
# starting with `from headroom.core import *`, and its @effect functions load too.
try:
    import fx_private  # noqa: F401
except ModuleNotFoundError as err:
    if err.name != 'fx_private': raise
