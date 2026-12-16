#!/usr/bin/env python3
"""Apply the pinned BakaSU v4.2.0-rc3 Manual Hook integration to Linux 5.10.3."""
from __future__ import annotations
import argparse
import re
import subprocess
from pathlib import Path

KERNEL_SHA = "8675b51ec28a3feafed4e230dd9f62f11b3d8903"
BAKASU_SHA = "239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb"
BAKASU_TAG = "v4.2.0-rc3"


def fail(message: str) -> None:
    raise SystemExit(f"ERROR: {message}")


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    count = text.count(old)
    if count != 1:
        fail(f"{label}: expected one exact source context, found {count}")
    return text.replace(old, new, 1)


def patch_function(text: str, signature: str, replacements: list[tuple[str, str]], label: str) -> str:
    if text.count(signature) != 1:
        fail(f"{label}: expected one function signature: {signature}")
    start = text.index(signature)
    end = text.find("\n}\n", start)
    if end < 0:
        fail(f"{label}: could not locate function end")
    end += 3
    function = text[start:end]
    for old, new in replacements:
        function = replace_once(function, old, new, label)
    return text[:start] + function + text[end:]


def read(path: Path) -> str:
    if not path.is_file():
        fail(f"required source file missing: {path}")
    return path.read_text(encoding="utf-8")


def write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def set_config(text: str, name: str, value: str) -> str:
    pattern = re.compile(rf"^(?:CONFIG_{re.escape(name)}=.*|# CONFIG_{re.escape(name)} is not set)$", re.M)
    replacement = f"CONFIG_{name}={value}" if value != "n" else f"# CONFIG_{name} is not set"
    matches = list(pattern.finditer(text))
    if len(matches) > 1:
        fail(f"defconfig has duplicate CONFIG_{name} entries")
    if matches:
        return text[:matches[0].start()] + replacement + text[matches[0].end():]
    return text.rstrip() + "\n" + replacement + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel-root", required=True, type=Path)
    parser.add_argument("--bakasu-root", required=True, type=Path)
    args = parser.parse_args()
    kernel = args.kernel_root.resolve()
    bakasu = args.bakasu_root.resolve()
    bakasu_kernel = bakasu / "kernel"

    if not (kernel / "Makefile").is_file():
        fail(f"not a kernel source tree: {kernel}")
    version = read(kernel / "Makefile")
    if not re.search(r"^VERSION = 5$", version, re.M) or not re.search(r"^PATCHLEVEL = 10$", version, re.M):
        fail("target source is not Linux 5.10")
    actual_kernel = git(kernel, "rev-parse", "HEAD")
    if actual_kernel != KERNEL_SHA:
        fail(f"kernel pin mismatch: {actual_kernel} != {KERNEL_SHA}")
    actual_bakasu = git(bakasu, "rev-parse", "HEAD")
    if actual_bakasu != BAKASU_SHA:
        fail(f"BakaSU pin mismatch: {actual_bakasu} != {BAKASU_SHA}")
    if not (bakasu_kernel / "Kbuild").is_file() or not (bakasu_kernel / "Kconfig").is_file():
        fail("pinned BakaSU kernel source is incomplete")
    if not (bakasu / ".git").exists():
        fail("BakaSU must be checked out as a Git submodule (parent .git metadata missing)")

    # BakaSU Kbuild assumes .git is a directory; a submodule uses a .git file.
    # Unshallow explicitly so KSU_VERSION and git describe use full pinned history.
    if git(bakasu, "rev-parse", "--is-shallow-repository") == "true":
        subprocess.check_call(["git", "-C", str(bakasu), "fetch", "--unshallow", "origin"])
    subprocess.check_call(["git", "-C", str(bakasu), "fetch", "origin",
                           f"refs/tags/{BAKASU_TAG}:refs/tags/{BAKASU_TAG}"])
    if git(bakasu, "rev-parse", f"refs/tags/{BAKASU_TAG}^{{}}") != BAKASU_SHA:
        fail("BakaSU release tag no longer resolves to the pinned commit")

    link = kernel / "drivers/kernelsu"
    if link.is_symlink():
        if link.resolve() != bakasu_kernel.resolve():
            fail(f"drivers/kernelsu points to unexpected source: {link.resolve()}")
    elif link.exists():
        fail("drivers/kernelsu exists and is not the pinned BakaSU symlink")
    else:
        link.symlink_to(bakasu_kernel, target_is_directory=True)

    kconfig_path = kernel / "drivers/Kconfig"
    kconfig = replace_once(read(kconfig_path), "endmenu\n",
                           'source "drivers/kernelsu/Kconfig"\n\nendmenu\n', "drivers/Kconfig")
    write(kconfig_path, kconfig)
    makefile_path = kernel / "drivers/Makefile"
    makefile = read(makefile_path)
    entry = "obj-$(CONFIG_KSU) += kernelsu/\n"
    if entry not in makefile:
        makefile = makefile.rstrip() + "\n\n# Pinned BakaSU v4.2.0-rc3\n" + entry
    write(makefile_path, makefile)

    exec_path = kernel / "fs/exec.c"
    source = read(exec_path)
    declaration = (
        "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
        "__attribute__((hot))\n"
        "extern int ksu_handle_execveat(int *fd, struct filename **filename_ptr,\n"
        "\t\t\t\tvoid *argv, void *envp, int *flags);\n"
        "__attribute__((hot))\n"
        "extern int ksu_handle_post_execveat(int *fd, struct filename **filename_ptr,\n"
        "\t\t\t\tvoid *argv, void *envp, int *flags, int *retval);\n"
        "#endif\n\n"
    )
    exec_sig = "static int do_execveat_common(int fd, struct filename *filename,"
    source = replace_once(source, exec_sig, declaration + exec_sig, "fs/exec.c declaration")
    source = patch_function(source, exec_sig, [
        ("\tif (IS_ERR(filename))",
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_execveat(&fd, &filename, &argv, &envp, &flags);\n"
         "#endif\n"
         "\tif (IS_ERR(filename))"),
        ("\nout_ret:\n\tputname(filename);",
         "\nout_ret:\n"
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_post_execveat(&fd, &filename, &argv, &envp, &flags, &retval);\n"
         "#endif\n"
         "\tputname(filename);")
    ], "fs/exec.c")
    write(exec_path, source)

    open_path = kernel / "fs/open.c"
    source = read(open_path)
    declaration = (
        "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
        "__attribute__((hot))\n"
        "extern int ksu_handle_faccessat(int *dfd, const char __user **filename_user,\n"
        "\t\t\t\tint *mode, int *flags);\n"
        "#endif\n\n"
    )
    faccess_sig = "SYSCALL_DEFINE3(faccessat, int, dfd, const char __user *, filename, int, mode)"
    source = replace_once(source, faccess_sig, declaration + faccess_sig, "fs/open.c declaration")
    source = patch_function(source, faccess_sig, [
        ("\treturn do_faccessat(dfd, filename, mode, 0);",
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_faccessat(&dfd, &filename, &mode, NULL);\n"
         "#endif\n"
         "\treturn do_faccessat(dfd, filename, mode, 0);")
    ], "fs/open.c faccessat")
    faccess2_sig = "SYSCALL_DEFINE4(faccessat2, int, dfd, const char __user *, filename, int, mode,"
    source = patch_function(source, faccess2_sig, [
        ("\treturn do_faccessat(dfd, filename, mode, flags);",
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_faccessat(&dfd, &filename, &mode, &flags);\n"
         "#endif\n"
         "\treturn do_faccessat(dfd, filename, mode, flags);")
    ], "fs/open.c faccessat2")
    write(open_path, source)

    stat_path = kernel / "fs/stat.c"
    source = read(stat_path)
    declarations = (
        "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
        "__attribute__((hot))\n"
        "extern int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);\n"
        "extern void ksu_handle_newfstat_ret(unsigned int *fd, struct stat __user **statbuf_ptr);\n"
        "#if defined(__ARCH_WANT_STAT64) || defined(__ARCH_WANT_COMPAT_STAT64)\n"
        "extern void ksu_handle_fstat64_ret(unsigned long *fd, struct stat64 __user **statbuf_ptr);\n"
        "#endif\n"
        "#endif\n\n"
    )
    source = replace_once(source, '#include "mount.h"\n', '#include "mount.h"\n\n' + declarations,
                         "fs/stat.c declarations")
    source = patch_function(source, "SYSCALL_DEFINE4(newfstatat, int, dfd, const char __user *, filename,", [
        ("\terror = vfs_fstatat(dfd, filename, &stat, flag);",
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_stat(&dfd, &filename, &flag);\n"
         "#endif\n"
         "\terror = vfs_fstatat(dfd, filename, &stat, flag);")
    ], "fs/stat.c newfstatat")
    source = patch_function(source, "SYSCALL_DEFINE2(newfstat, unsigned int, fd, struct stat __user *, statbuf)", [
        ("\treturn error;",
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_newfstat_ret(&fd, &statbuf);\n"
         "#endif\n"
         "\treturn error;")
    ], "fs/stat.c newfstat")
    source = patch_function(source, "SYSCALL_DEFINE2(fstat64, unsigned long, fd,", [
        ("\treturn error;",
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_fstat64_ret(&fd, &statbuf);\n"
         "#endif\n"
         "\treturn error;")
    ], "fs/stat.c fstat64")
    source = patch_function(source, "SYSCALL_DEFINE4(fstatat64, int, dfd,", [
        ("\terror = vfs_fstatat(dfd, filename, &stat, flag);",
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_stat(&dfd, &filename, &flag);\n"
         "#endif\n"
         "\terror = vfs_fstatat(dfd, filename, &stat, flag);")
    ], "fs/stat.c fstatat64")
    write(stat_path, source)

    reboot_path = kernel / "kernel/reboot.c"
    source = read(reboot_path)
    reboot_sig = "SYSCALL_DEFINE4(reboot, int, magic1, int, magic2, unsigned int, cmd,"
    declaration = (
        "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
        "extern int ksu_handle_sys_reboot(int magic1, int magic2, unsigned int cmd, void __user **arg);\n"
        "#endif\n\n"
    )
    source = replace_once(source, reboot_sig, declaration + reboot_sig, "kernel/reboot.c declaration")
    source = patch_function(source, reboot_sig, [
        ("\tint ret = 0;\n",
         "\tint ret = 0;\n\n"
         "#ifdef CONFIG_KSU_MANUAL_HOOK\n"
         "\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);\n"
         "#endif\n")
    ], "kernel/reboot.c")
    write(reboot_path, source)

    defconfig_path = kernel / "arch/arm64/configs/beryllium_defconfig"
    defconfig = read(defconfig_path)
    for required in ("KALLSYMS_ALL", "COMPAT", "SECURITY_SELINUX"):
        if not re.search(rf"^CONFIG_{required}=y$", defconfig, re.M):
            fail(f"baseline defconfig must retain CONFIG_{required}=y")
    for name, value in (
        ("KSU", "y"),
        ("KSU_MANUAL_HOOK", "y"),
        ("KSU_MANUAL_HOOK_AUTO_SETUID_HOOK", "y"),
        ("KSU_MANUAL_HOOK_AUTO_INITRC_HOOK", "y"),
        ("KSU_MANUAL_HOOK_AUTO_INPUT_HOOK", "y"),
        ("KSU_TRACEPOINT_HOOK", "n"),
        ("KSU_SUSFS", "n")
    ):
        defconfig = set_config(defconfig, name, value)
    write(defconfig_path, defconfig)

    required_markers = {
        "fs/exec.c": ("ksu_handle_execveat", "ksu_handle_post_execveat"),
        "fs/open.c": ("ksu_handle_faccessat",),
        "fs/stat.c": ("ksu_handle_stat", "ksu_handle_newfstat_ret", "ksu_handle_fstat64_ret"),
        "kernel/reboot.c": ("ksu_handle_sys_reboot",)
    }
    for rel, markers in required_markers.items():
        content = read(kernel / rel)
        for marker in markers:
            if marker not in content:
                fail(f"required BakaSU hook marker missing: {rel}: {marker}")
    for rel, marker in (
        ("fs/read_write.c", "ksu_vfs_read_hook"),
        ("security/selinux/hooks.c", "is_ksu_transition"),
        ("security/security.c", "ksu_handle_rename")
    ):
        if marker in read(kernel / rel):
            fail(f"incompatible legacy BakaSU hook found: {rel}: {marker}")

    print("BakaSU v4.2.0-rc3 Manual Hook source integration prepared.")
    print("Pinned source: " + BAKASU_SHA)
    print("Selected hooks: execveat pre/post, faccessat/faccessat2, native+compat stat, reboot.")
    print("Automatic LSM setuid/initrc and input-handler hooks enabled.")
    print("CONFIG_KALLSYMS_ALL=y and CONFIG_COMPAT=y retained; SUSFS/Tracepoint disabled.")
    print("Source preparation only; compile, runtime and physical-device tests remain required.")


if __name__ == "__main__":
    main()
