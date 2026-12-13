#!/usr/bin/env python3
"""Sets a thin 64-bit Mach-O executable's LC_UUID to a fixed value.

macOS ties the Local Network permission to the main executable's UUID (Apple TN3179), and the linker makes a new
UUID on every build. Without this, each rebuild is silently blocked from Home Assistant on the home network (and falls
back to the cloud) while System Settings still shows the permission on. Run it before codesign.

Usage: fixed-uuid.py <binary> <uuid>     (make the uuid once per app with `uuidgen` and keep it)
"""
import struct
import sys
import uuid

path, value = sys.argv[1], uuid.UUID(sys.argv[2]).bytes
data = bytearray(open(path, "rb").read())
(magic,) = struct.unpack_from("<I", data, 0)
if magic != 0xFEEDFACF:
    sys.exit("expected a thin 64-bit Mach-O (build for one architecture)")
(ncmds,) = struct.unpack_from("<I", data, 16)
off = 32  # size of mach_header_64
for _ in range(ncmds):
    cmd, size = struct.unpack_from("<II", data, off)
    if cmd == 0x1B:  # LC_UUID
        data[off + 8 : off + 24] = value
        open(path, "wb").write(data)
        sys.exit(0)
    off += size
sys.exit("no LC_UUID load command found")
