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
    subprocess.call("clang -c -fPIC ./mem_check.c -o /tmp/mallocnuker/libmemnuke.o".split())
    subprocess.call("clang -shared -Wl,-soname=libmemnuke.so.1 -o /tmp/mallocnuker/libmemnuke.so /tmp/mallocnuker/libmemnuke.o".split())

def test(targets: str, show_stdout: bool, stdin: bytes | None, stop_after_fail: bool, show_fails_only: bool) -> int:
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
    mallocs = err.count('malloc-nuker-malloc-marker')
    if not show_fails_only or process.returncode < 0:    
        frees = err.count('malloc-nuker-free')
        
        print("Leaks results:")
        if mallocs == frees:
            print(f"\x1b[32mMallocs: {mallocs}\nFrees: {frees}\x1b[0m")
        else:
            print(f"\x1b[33mMallocs: {mallocs}\nFrees: {frees}\x1b[0m")
        print("Please note that some allocations from shared libraries can leak.")

        if process.returncode < 0:
            print(f"\x1b[31mCrashed with malloc {targets}! Return code : {process.returncode}. Signal name: {signal.Signals(abs(process.returncode)).name if abs(process.returncode) < 31 else "unknown"}\x1b[0m")
            regex = re.compile("malloc-nuker-malloc-trace-start\n(.+?\n)malloc-nuker-malloc-trace-end", re.S)
            trace = regex.findall(err)
            for malloc_i, trace_log in enumerate(trace):
                print(f"Malloc {malloc_i} trace:")
                regex = re.compile(r"\[0x.+\]")
                lines = regex.findall(trace_log)
                lines = [e[1:-1] for e in lines]
                lines = subprocess.check_output(f"addr2line -C -e {sys.argv[1]}".split() + lines).decode().strip().split("\n")
                trace_lines = trace_log.strip().split("\n")
                for i, line in enumerate(trace_lines):
                    if lines[i] and lines[i][0] != "?":
                        print(regex.sub(f"[{lines[i]}]", line))
                    else:
                        print(line)
            if not trace:
                print("\x1b[31mCannot recover trace!\x1b[0m")
        else:
            print(f"Exit after fail of malloc {targets}. Return code : {process.returncode}")
    return mallocs

def brut_test(max_malloc: int, show_stdout: bool, stdin: bytes | None, stop_after_fail: bool, malloc_start: int, show_fails_only: bool):
    for i in range(malloc_start, malloc_start + max_malloc):
        alloc_amount = test(str(i), show_stdout, stdin, stop_after_fail, show_fails_only)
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
        test(targets, show_stdout == "yes", stdin, False, False)
    else:
        malloc_max = ask("Test amount? ", lambda resp: resp.isdigit())
        malloc_start = ask("Start index? ", lambda resp: resp.isdigit())
        stop_after_fail = ask("Fail every mallocs after first fail (yes/no)? ", lambda resp: resp == "yes" or resp == "no")
        show_fails_only = ask("Only show fails (yes/no)? ", lambda resp: resp == "yes" or resp == "no")
        brut_test(int(malloc_max), show_stdout == "yes", stdin, stop_after_fail == "yes", int(malloc_start), show_fails_only)
        

if __name__ == "__main__":
    main()
