"""Rig picker: image based control pickers for the rigs built by rigging.builder.

    data.py     picker documents (json + background images), library, scene rig detection (no Qt)
    pose.py     mirror names, select mirror, mirror / flip / reset / key poses (no Qt)
    capture.py  viewport snapshots used as backgrounds, world -> image projection (no Qt)
    ui.py       dockable picker window (animate and edit modes)

Launch:
    from rigging.picker import ui
    ui.show()
"""
