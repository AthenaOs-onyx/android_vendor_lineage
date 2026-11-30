#!/usr/bin/env python3
#
# SPDX-FileCopyrightText: 2026 ZeroOne OS
# SPDX-License-Identifier: Apache-2.0
#
"""Fit a ZeroOne boot animation to a panel without touching its frames.

bootanimation draws every frame at the size on the first line of desc.txt, centred on the
screen, and scales the PNGs onto it. The ZeroOne animations are authored at 1080x2160, so only
that line changes: the largest size of the same aspect that fits the panel. Frames stay as they
are and the zip stays uncompressed (bootanimation maps the entries).

Usage: fit_bootanimation.py SRC.zip DST.zip PANEL_WIDTH PANEL_HEIGHT
A panel size of 0 copies the animation unchanged.
"""

import sys
import zipfile


def fitted(width, height, panel_width, panel_height):
    if min(width, height, panel_width, panel_height) <= 0:
        return width, height
    scale = min(panel_width / width, panel_height / height)
    return int(width * scale), int(height * scale)


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]
    panel_width, panel_height = int(sys.argv[3]), int(sys.argv[4])

    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_STORED) as zout:
        for info in zin.infolist():
            data = zin.read(info)
            if info.filename == "desc.txt":
                lines = data.decode().split("\n")
                fields = lines[0].split()
                width, height = fitted(int(fields[0]), int(fields[1]), panel_width, panel_height)
                lines[0] = " ".join([str(width), str(height)] + fields[2:])
                data = "\n".join(lines).encode()
            out = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            out.compress_type = zipfile.ZIP_STORED
            out.external_attr = info.external_attr
            zout.writestr(out, data)


if __name__ == "__main__":
    main()
