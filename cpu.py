"""The CPU time of a running process and of its children that have ended. ps does not count those children."""
import ctypes
import os
import sys


class Timebase(ctypes.Structure):
    _fields_ = [("numer", ctypes.c_uint32), ("denom", ctypes.c_uint32)]


class ResourceUsage(ctypes.Structure):
    # struct rusage_info_v1 of <sys/resource.h>
    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [
        (name, ctypes.c_uint64)
        for name in ("user", "system", "idle_wakeups", "interrupt_wakeups", "page_ins", "wired", "resident", "footprint",
                     "start", "exit", "child_user", "child_system", "child_idle_wakeups", "child_interrupt_wakeups",
                     "child_page_ins", "child_elapsed")
    ]


def macos_cpu_seconds(pid):
    system = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    usage, timebase = ResourceUsage(), Timebase()
    if system.proc_pid_rusage(pid, 1, ctypes.byref(usage)):
        return None
    system.mach_timebase_info(ctypes.byref(timebase))
    ticks = usage.user + usage.system + usage.child_user + usage.child_system
    return ticks * timebase.numer / timebase.denom / 1e9


def linux_cpu_seconds(pid):
    try:
        with open(f"/proc/{pid}/stat") as stat:
            fields = stat.read().rpartition(")")[2].split()
    except FileNotFoundError:
        return None
    # utime, stime, cutime and cstime
    return sum(int(ticks) for ticks in fields[11:15]) / os.sysconf("SC_CLK_TCK")


def cpu_seconds(pid):
    """None if the process has ended."""
    return macos_cpu_seconds(pid) if sys.platform == "darwin" else linux_cpu_seconds(pid)
