"""Small Windows virtual-allocation preflight for local inference admission."""

from __future__ import annotations

import ctypes
import platform
from dataclasses import dataclass


@dataclass(frozen=True)
class ProbeResult:
    requested_bytes: int
    succeeded: bool
    error: str = ""


def probe_virtual_allocation(requested_bytes: int) -> ProbeResult:
    """Attempt and immediately release one contiguous committed region.

    This is deliberately only a signal: success does not guarantee Ollama's
    allocator will succeed, and failure should cause deferral rather than a
    crash. Non-Windows hosts return an explicit unsupported result.
    """
    if requested_bytes <= 0:
        return ProbeResult(requested_bytes, False, "requested_bytes must be positive")
    if platform.system() != "Windows":
        return ProbeResult(requested_bytes, False, "unsupported platform")
    kernel32 = ctypes.windll.kernel32
    kernel32.VirtualAlloc.restype = ctypes.c_void_p
    kernel32.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32]
    ptr = kernel32.VirtualAlloc(None, requested_bytes, 0x3000, 0x04)  # reserve|commit, RW
    if not ptr:
        return ProbeResult(requested_bytes, False, f"VirtualAlloc failed: {ctypes.get_last_error()}")
    kernel32.VirtualFree(ptr, 0, 0x8000)  # MEM_RELEASE
    return ProbeResult(requested_bytes, True)
