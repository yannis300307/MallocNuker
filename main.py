import subprocess
import os
import sys
import re
import types
import signal

def ask(prompt: str, check_function: types.FunctionType) -> str:
    resp = input(prompt)
    while not check_function(resp):
        resp = input(prompt)
    return resp

def build_wrapper_lib():
    print("Building libmemnuke...")
    if not os.path.isdir("/tmp/mallocnuker"):
        os.mkdir("/tmp/mallocnuker")
    subprocess.call("gcc -c -fPIC ./mem_check.c -o /tmp/mallocnuker/libmemnuke.o".split())
    subprocess.call("gcc -shared -Wl,-soname=libmemnuke.so.1 -o /tmp/mallocnuker/libmemnuke.so /tmp/mallocnuker/libmemnuke.o".split())

def test(targets: str, show_stdout: bool, stdin: bytes | None, stop_after_fail: bool) -> int:
    env = os.environ.copy()

    env["MALLOC_NUKER_TARGETS"] = targets
    env["LD_PRELOAD"] = "/tmp/mallocnuker/libmemnuke.so"
    if stop_after_fail:
        env["MALLOC_NUKER_STOP_AFTER_FAIL"] = "yes"

    if stdin is not None:
        pipe_stdin = subprocess.PIPE
    else:
        pipe_stdin = None
    if show_stdout:
        pipe_stdout = None
    else:
        pipe_stdout = subprocess.PIPE
        
    process = subprocess.Popen(sys.argv[1:], stderr=subprocess.PIPE, stdout=pipe_stdout, stdin=pipe_stdin, env=env)

    if stdin:
        _, err = process.communicate(input=stdin)
    else:
        _, err = process.communicate()

    err = err.decode()
    mallocs = err.count('malloc-nuker-malloc')
    frees = err.count('malloc-nuker-free')
    print("Leaks results:")
    if mallocs == frees:
        print(f"\x1b[32mMallocs: {mallocs}\nFrees: {frees}\x1b[0m")
    else:
        print(f"\x1b[33mMallocs: {mallocs}\nFrees: {frees}\x1b[0m")
    print("Please note that some allocations from shared libraries can leak.")

    if process.returncode < 0:
        print(f"\x1b[31mFailed with malloc {targets}! Return code : {process.returncode}. Signal name: {signal.Signals(abs(process.returncode)).name if abs(process.returncode) < 31 else "unknown"}\x1b[0m")
    else:
        print(f"Exit after fail of malloc {targets}. Return code : {process.returncode}")
    return mallocs

def brut_test(max_malloc: int, show_stdout: bool, stdin: bytes | None, stop_after_fail: bool, malloc_start: int):
    for i in range(malloc_start, max_malloc):
        alloc_amount = test(str(i), show_stdout, stdin, stop_after_fail)
        if alloc_amount < i + 1:
            break

def main():
    if len(sys.argv) < 2:
        print("Malloc Nuker needs at least an argument [executable]")
        return
    if not os.path.isfile("/tmp/mallocnuker/libmemnuke.so"):
        build_wrapper_lib()
        
    show_stdout = ask("Show stdout (yes/no)? ", lambda resp: resp == "yes" or resp == "no")
    mode = ask("Test mode (brut/manual)? ", lambda resp: resp == "brut" or resp == "manual")
    stdin = input("Path to stdin file (leave blank for default stdin)? ")
    if stdin:
        with open(stdin, "rb") as f:
            stdin = f.read()
    else:
        stdin = None
    if (mode == "manual"):
        targets = ask("Targeted mallocs > ", lambda resp: re.fullmatch(r"^\d+(?:,\d+)*", resp) is not None)
        test(targets, show_stdout == "yes", stdin, False)
    else:
        malloc_max = ask("Test amount? ", lambda resp: resp.isdigit())
        malloc_start = ask("Start index? ", lambda resp: resp.isdigit())
        stop_after_fail = ask("Fail every mallocs after first fail (yes/no)? ", lambda resp: resp == "yes" or resp == "no")
        brut_test(int(malloc_max), show_stdout == "yes", stdin, stop_after_fail == "yes", int(malloc_start))
        

if __name__ == "__main__":
    main()
