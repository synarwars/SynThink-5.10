#!/usr/bin/env python3
"""Apply BakaSU v4.2.0-rc3 manual hook call sites to the pinned Linux 5.10 tree."""
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()


def insert_after_in_function(source: str, function: str, anchor: str,
                              insertion: str, marker: str) -> str:
    if marker in source:
        return source
    start = source.find(function)
    if start < 0:
        raise SystemExit(f"missing function anchor: {function}")
    pos = source.find(anchor, start)
    if pos < 0:
        raise SystemExit(f"missing insertion anchor in {function}: {anchor!r}")
    pos += len(anchor)
    return source[:pos] + insertion + source[pos:]


def insert_before_once(source: str, anchor: str, insertion: str,
                       marker: str) -> str:
    if marker in source:
        return source
    pos = source.find(anchor)
    if pos < 0:
        raise SystemExit(f"missing insertion anchor: {anchor!r}")
    return source[:pos] + insertion + source[pos:]


# fs/exec.c: pre-exec and post-exec hooks must bracket the common exec path.
path = root / "fs/exec.c"
text = path.read_text()
text = insert_after_in_function(
    text, "static int do_execveat_common(",
    "\tint retval;\n",
    """
#ifdef CONFIG_KSU_MANUAL_HOOK
\textern int ksu_handle_execveat(int *fd, struct filename **filename_ptr,
\t\t\t\t       void *argv, void *envp, int *flags);
\textern int ksu_handle_post_execveat(int *fd,
\t\t\t\t\t    struct filename **filename_ptr,
\t\t\t\t\t    void *argv, void *envp,
\t\t\t\t\t    int *flags, int *retval);
#endif

""",
    "ksu_handle_post_execveat")
text = insert_after_in_function(
    text, "static int do_execveat_common(",
    "\tif (IS_ERR(filename))\n\t\treturn PTR_ERR(filename);\n",
    """
#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_execveat(&fd, &filename, &argv, &envp, &flags);
#endif

""",
    "ksu_handle_execveat(&fd")
text = insert_after_in_function(
    text, "static int do_execveat_common(",
    "out_ret:\n",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_post_execveat(&fd, &filename, &argv, &envp, &flags, &retval);
#endif
""",
    "ksu_handle_post_execveat(&fd")
path.write_text(text)

# fs/open.c: the shared do_faccessat path covers faccessat/access variants.
path = root / "fs/open.c"
text = path.read_text()
text = insert_after_in_function(
    text, "static long do_faccessat(",
    "\tconst struct cred *old_cred = NULL;\n",
    """
#ifdef CONFIG_KSU_MANUAL_HOOK
\textern int ksu_handle_faccessat(int *dfd,
\t\t\t\t\tconst char __user **filename_user,
\t\t\t\t\tint *mode, int *flags);
\tksu_handle_faccessat(&dfd, &filename, &mode, &flags);
#endif

""",
    "ksu_handle_faccessat(&dfd")
path.write_text(text)

# fs/stat.c: native and compat path/stat return hooks.
path = root / "fs/stat.c"
text = path.read_text()
text = insert_before_once(
    text,
    "#if !defined(__ARCH_WANT_STAT64) || defined(__ARCH_WANT_SYS_NEWFSTATAT)",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_stat(int *dfd, const char __user **filename_user,
\t\t\t   int *flags);
extern void ksu_handle_newfstat_ret(unsigned int *fd,
\t\t\t\t    struct stat __user **statbuf_ptr);
#if defined(__ARCH_WANT_STAT64) || defined(__ARCH_WANT_COMPAT_STAT64)
extern void ksu_handle_fstat64_ret(unsigned long *fd,
\t\t\t\t   struct stat64 __user **statbuf_ptr);
#endif
#endif

""",
    "extern int ksu_handle_stat")
text = insert_after_in_function(
    text, "SYSCALL_DEFINE4(newfstatat",
    "\tint error;\n",
    """
#ifdef CONFIG_KSU_MANUAL_HOOK
\t/* BakaSU native stat path hook */\n\tksu_handle_stat(&dfd, &filename, &flag);
#endif
""",
    "BakaSU native stat path hook")
text = insert_after_in_function(
    text, "SYSCALL_DEFINE2(newfstat",
    "\t\terror = cp_new_stat(&stat, statbuf);\n",
    """
#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (!error)
\t\tksu_handle_newfstat_ret(&fd, &statbuf);
#endif
""",
    "ksu_handle_newfstat_ret(&fd")
text = insert_after_in_function(
    text, "SYSCALL_DEFINE2(fstat64",
    "\t\terror = cp_new_stat64(&stat, statbuf);\n",
    """
#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (!error)
\t\tksu_handle_fstat64_ret(&fd, &statbuf);
#endif
""",
    "ksu_handle_fstat64_ret(&fd")
text = insert_after_in_function(
    text, "SYSCALL_DEFINE4(fstatat64",
    "\tint error;\n",
    """
#ifdef CONFIG_KSU_MANUAL_HOOK
\t/* BakaSU compat stat path hook */\n\tksu_handle_stat(&dfd, &filename, &flag);
#endif
""",
    "BakaSU compat stat path hook")
path.write_text(text)

# kernel/reboot.c: expose the BakaSU descriptor-install command before CAP_SYS_BOOT.
path = root / "kernel/reboot.c"
text = path.read_text()
text = insert_after_in_function(
    text, "SYSCALL_DEFINE4(reboot",
    "\tint ret = 0;\n",
    """
#ifdef CONFIG_KSU_MANUAL_HOOK
\textern int ksu_handle_sys_reboot(int magic1, int magic2,
\t\t\t\t\t unsigned int cmd, void __user **arg);
\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);
#endif

""",
    "ksu_handle_sys_reboot(magic1")
path.write_text(text)

# Verify all required manual-hook markers after applying the transformation.
checks = {
    "fs/exec.c": ["ksu_handle_execveat(&fd", "ksu_handle_post_execveat(&fd"],
    "fs/open.c": ["ksu_handle_faccessat(&dfd"],
    "fs/stat.c": ["BakaSU native stat path hook", "BakaSU compat stat path hook",
                  "ksu_handle_newfstat_ret(&fd", "ksu_handle_fstat64_ret(&fd"],
    "kernel/reboot.c": ["ksu_handle_sys_reboot(magic1"],
}
for relative, markers in checks.items():
    content = (root / relative).read_text()
    for marker in markers:
        if marker not in content:
            raise SystemExit(f"manual hook marker missing: {relative}: {marker}")

print("BakaSU v4.2.0-rc3 manual hook call sites staged.")
