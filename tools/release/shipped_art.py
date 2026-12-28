"""Explicit manifest of approved untracked art shipped from the maintainer's disk.

Only folders or files listed in SHIPPED_ART are copied into frozen installers and release zips
(never read from git; work-in-progress art outside this list is never shipped). Both
freeze_installer.py and make_release.py refuse to build if any listed entry is missing or empty.
"""

SHIPPED_ART = (
    'art/items3d',         # rendered item icons (items.py)
    'art/portraits-game',  # painted L-size portraits (portraits.py)
    'art/sprite3d',        # rendered creature BAMs (sprite3d.py)
    'art/ui-kit/darksun-b',  # the interface's hide and clay textures (ui_kit.py)
)
