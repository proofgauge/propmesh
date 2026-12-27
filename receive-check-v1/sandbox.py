"""Install a syscall allowlist on the trusted analysis process, then test its boundary."""

import ctypes as ct
import errno, os, resource, signal, sys


def seal(settings):
    caps = settings["limits"]
    ceiling = int(caps["memory_mb"]) * 1024**2
    resource.setrlimit(resource.RLIMIT_AS, (ceiling, ceiling))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (caps["seconds"], caps["seconds"]))
    lib = ct.CDLL("libseccomp.so.2")
    ptr = ct.c_void_p
    lib.seccomp_init.argtypes = [ct.c_uint32]
    lib.seccomp_init.restype = ptr
    lib.seccomp_syscall_resolve_name.argtypes = [ct.c_char_p]
    lib.seccomp_rule_add.argtypes = [ptr, ct.c_uint32, ct.c_int, ct.c_uint]
    lib.seccomp_load.argtypes = [ptr]
    lib.seccomp_release.argtypes = [ptr]
    lib.seccomp_release.restype = None
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not ctx:
        raise RuntimeError("sandbox init")
    # Only memory, inherited pipes, timing, process-local bookkeeping and exit.
    allow = """read readv write writev close lseek fstat newfstatat
        brk mmap munmap mremap mprotect madvise futex futex_waitv
        clock_gettime clock_nanosleep gettimeofday time times getrusage
        rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack
        getpid gettid getuid geteuid getgid getegid sched_yield sched_getaffinity
        uname sysinfo getrandom exit exit_group restart_syscall"""
    for name in allow.split():
        n = lib.seccomp_syscall_resolve_name(name.encode())
        if n >= 0 and lib.seccomp_rule_add(ctx, 0x7FFF0000, n, 0) != 0:
            raise RuntimeError("sandbox rule")
    if lib.seccomp_load(ctx) != 0:
        raise RuntimeError("sandbox load")
    lib.seccomp_release(ctx)
    # An inert read-only probe must be refused.
    try:
        fd = os.open(os.devnull, os.O_RDONLY)
    except PermissionError as ex:
        if ex.errno == errno.EPERM:
            return
        raise
    os.close(fd)
    raise RuntimeError("unexpected open")
