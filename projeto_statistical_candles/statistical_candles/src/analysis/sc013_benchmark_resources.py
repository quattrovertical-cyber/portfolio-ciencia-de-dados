"""Windows resource observations for G0. No new dependencies or RNG."""
import ctypes as C
from ctypes import wintypes as W
import multiprocessing as mp
import os
import threading
import time

SIZE=C.c_size_t
U64=C.c_ulonglong
K=C.WinDLL("kernel32",use_last_error=True)
P=C.WinDLL("psapi",use_last_error=True)

class Memory(C.Structure):
    _fields_=[("length",W.DWORD),("load",W.DWORD),("total",U64),("available",U64),
              ("total_page",U64),("available_page",U64),("total_virtual",U64),
              ("available_virtual",U64),("extended",U64)]

class Counters(C.Structure):
    _fields_=[("cb",W.DWORD),("faults",W.DWORD)]+[(n,SIZE) for n in
        ("peak_working","working","quota_peak_paged","quota_paged","quota_peak_nonpaged",
         "quota_nonpaged","pagefile","peak_pagefile","private")]

class Basic(C.Structure):
    _fields_=[("per_process",C.c_longlong),("per_job",C.c_longlong),("flags",W.DWORD),
              ("min_working",SIZE),("max_working",SIZE),("active_limit",W.DWORD),
              ("affinity",SIZE),("priority",W.DWORD),("scheduling",W.DWORD)]

class IO(C.Structure):
    _fields_=[(n,U64) for n in ("reads","writes","other","read_bytes","write_bytes","other_bytes")]

class Extended(C.Structure):
    _fields_=[("basic",Basic),("io",IO),("process_limit",SIZE),("job_limit",SIZE),
              ("peak_process",SIZE),("peak_job",SIZE)]

class CpuRate(C.Structure):
    _fields_=[("flags",W.DWORD),("rate",W.DWORD)]

K.GetCurrentProcess.restype=W.HANDLE
K.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]
K.OpenProcess.restype=W.HANDLE
K.CloseHandle.argtypes=[W.HANDLE]
K.IsProcessInJob.argtypes=[W.HANDLE,W.HANDLE,C.POINTER(W.BOOL)]
K.QueryInformationJobObject.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.POINTER(W.DWORD)]
K.GlobalMemoryStatusEx.argtypes=[C.POINTER(Memory)]
P.GetProcessMemoryInfo.argtypes=[W.HANDLE,C.POINTER(Counters),W.DWORD]

def checked(ok):
    if not ok:
        raise C.WinError(C.get_last_error())

def resources():
    m=Memory(); m.length=C.sizeof(m)
    checked(K.GlobalMemoryStatusEx(C.byref(m)))
    in_job=W.BOOL()
    checked(K.IsProcessInJob(K.GetCurrentProcess(),None,C.byref(in_job)))
    cpus=os.process_cpu_count() or 1
    result={"logical_cpus":os.cpu_count(),"usable_cpus":cpus,"physical_total":int(m.total),
            "physical_available":int(m.available),"commit_available":int(m.available_page),
            "in_job":bool(in_job.value),"job_limits":None}
    if in_job.value:
        ext=Extended(); cpu=CpuRate()
        checked(K.QueryInformationJobObject(None,9,C.byref(ext),C.sizeof(ext),None))
        checked(K.QueryInformationJobObject(None,15,C.byref(cpu),C.sizeof(cpu),None))
        flags=ext.basic.flags
        result["job_limits"]={"flags":int(flags),"process_memory":int(ext.process_limit) if flags&0x100 else None,
            "job_memory":int(ext.job_limit) if flags&0x200 else None,
            "active_processes":int(ext.basic.active_limit) if flags&8 else None,
            "cpu_flags":int(cpu.flags),"cpu_rate_raw":int(cpu.rate)}
        # Hard caps are expressed in hundredths of a percent. Weight/min-max
        # policies and nested-job effective quotas cannot be established here.
        if cpu.flags&1 and cpu.flags&4:
            result["usable_cpus"]=min(cpus,max(1,int((os.cpu_count() or 1)*cpu.rate/10000)))
    return result

def process_memory(pid):
    h=K.OpenProcess(0x1000|0x0010,False,pid)
    if not h:
        return None
    try:
        m=Counters(); m.cb=C.sizeof(m)
        if not P.GetProcessMemoryInfo(h,C.byref(m),m.cb):
            return None
        return int(m.working),int(m.private)
    finally:
        K.CloseHandle(h)

class Monitor:
    """Sample sum of parent + active worker working sets and private bytes.

    Sampling is not a guaranteed true peak; shared pages may be counted twice.
    """
    def __init__(self,interval=.05):
        self.interval=interval
        self.stop=threading.Event()
        self.peak_rss=self.peak_private=self.samples=self.missed=0
        self.max_children=0
        self.error=None

    def sample(self):
        pids={os.getpid(),*(p.pid for p in mp.active_children() if p.pid is not None)}
        self.max_children=max(self.max_children,len(pids)-1)
        values=[process_memory(pid) for pid in pids]
        self.missed+=sum(x is None for x in values)
        values=[x for x in values if x is not None]
        self.peak_rss=max(self.peak_rss,sum(x[0] for x in values))
        self.peak_private=max(self.peak_private,sum(x[1] for x in values))
        self.samples+=1

    def loop(self):
        try:
            while not self.stop.wait(self.interval):
                self.sample()
        except Exception as exc:
            self.error=repr(exc)

    def __enter__(self):
        self.sample()
        self.thread=threading.Thread(target=self.loop,daemon=True)
        self.thread.start()
        return self

    def __exit__(self,*args):
        self.stop.set()
        self.thread.join()
        self.sample()

    def report(self):
        return {"interval_seconds":self.interval,"peak_sampled_rss_bytes":self.peak_rss,
                "peak_sampled_private_bytes":self.peak_private,"samples":self.samples,
                "missed_process_samples":self.missed,"max_observed_children":self.max_children,
                "monitor_error":self.error}

def feasible(snapshot,workers):
    """Conservative pre-screen, not a hard memory guarantee."""
    # Reserve 1 GiB for parent and 512 MiB for each worker, with 50% headroom.
    estimate=(1024+512*workers)*1024**2
    if workers>snapshot["usable_cpus"]:
        return False,"CPU capacity",estimate
    if estimate>min(snapshot["physical_available"],snapshot["commit_available"])//2:
        return False,"RAM/commit headroom",estimate
    limits=snapshot["job_limits"]
    if limits:
        # No reliable remaining shared-job budget; do not assume it.
        if limits["job_memory"] is not None or limits["active_processes"] is not None:
            return False,"shared job budget unknown",estimate
        if limits["process_memory"] is not None and limits["process_memory"]<1024**3:
            return False,"per-process job memory limit",estimate
        if workers>1 and limits["cpu_flags"]&1 and not limits["cpu_flags"]&4:
            return False,"non-hard-cap CPU quota not resolved",estimate
    return True,None,estimate
