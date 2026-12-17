#!/usr/bin/env python3
"""Check the arm64 and versioned arm64e slices of the staged tweak."""

import struct
import sys
from pathlib import Path


# mach/machine.h: CPU_SUBTYPE_ARM64E (2) alone denotes the pre-iOS 14 ABI.
CPU_TYPE_ARM64 = 0x0100000C
ARM64E = 2
PTRAUTH_ABI = 0x80000000


def check_abi(data: bytes) -> None:
    magic, count = struct.unpack_from(">II", data)
    if magic != 0xCAFEBABE or count != 2:
        raise ValueError("expected a universal arm64 + arm64e dylib")

    subtypes = set()
    for i in range(count):
        cpu, subtype, offset, size, _ = struct.unpack_from(">5I", data, 8 + i * 20)
        if size < 32 or offset + size > len(data):
            raise ValueError("invalid Mach-O slice bounds")
        header = struct.unpack_from("<4I", data, offset)
        if cpu != CPU_TYPE_ARM64 or header != (0xFEEDFACF, cpu, subtype, 6):
            raise ValueError("invalid or mismatched ARM64 dylib header")
        if subtype == ARM64E:
            raise ValueError(
                "arm64e.old detected; clean and rebuild with a modern iOS "
                "toolchain (https://theos.dev/docs/arm64e-deployment)"
            )
        subtypes.add(subtype)

    if subtypes != {0, PTRAUTH_ABI | ARM64E}:
        raise ValueError("expected arm64 and arm64e userspace ABI v0")


if __name__ == "__main__":
    try:
        check_abi(Path(sys.argv[1]).read_bytes())
    except (OSError, ValueError, struct.error) as error:
        sys.exit(f"BadAppleSB: {error}")
    print("BadAppleSB: arm64 + arm64e userspace ABI v0 OK")
