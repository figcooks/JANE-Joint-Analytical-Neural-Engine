"""Bounded, session-local stage timings. Nested timings overlap."""
from collections import defaultdict, deque
from contextvars import ContextVar
from time import perf_counter_ns
from .telemetry import stats

current = ContextVar("profile",default=None)


def peak_memory_bytes():
    import sys
    if sys.platform != "win32":
        return None
    import ctypes as c
    # PROCESS_MEMORY_COUNTERS starts with two DWORDs and eight SIZE_T fields.
    class Counters(c.Structure):
        _fields_ = [("size",c.c_uint32),("faults",c.c_uint32),("peak",c.c_size_t),
                    ("remaining",c.c_size_t*7)]
    data = Counters()
    data.size = c.sizeof(data)
    if c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(-1),c.byref(data),data.size):
        return data.peak
    return None


class Profile:
    def __init__(self):
        self.samples = defaultdict(lambda:deque(maxlen=100000))

    def report(self):
        return {k:stats(v)|{"max":max(v)} for k,v in self.samples.items() if v}


def record(name,start):
    profile = current.get()
    if profile is not None:
        profile.samples[name].append((perf_counter_ns()-start)/1e6)


def timed(name,fn,*args,**kwargs):
    if current.get() is None:
        return fn(*args,**kwargs)
    start = perf_counter_ns()
    try:
        return fn(*args,**kwargs)
    finally:
        record(name,start)
