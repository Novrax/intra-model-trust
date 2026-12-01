"""Executed as a string in the child interpreter. Record calls into project src/."""
import json
import os
import runpy
import sys

fd = int(sys.argv.pop(1))
args = sys.argv[1:]
root = os.getcwd() + os.sep
source = root + "src" + os.sep
seen = set()


def observe(frame, event, arg):
    if event != "call" or not frame.f_code.co_filename.startswith(source):
        return
    caller = frame.f_back
    if caller is None:
        return
    record = (os.path.relpath(frame.f_code.co_filename, root), frame.f_code.co_name,
              caller.f_code.co_filename.removeprefix(root), caller.f_code.co_name)
    if record not in seen and len(seen) < 512:
        seen.add(record)
        os.write(fd, (json.dumps(record) + "\n").encode())


sys.setprofile(observe)
if args[0] == "-m":
    sys.argv = args[1:]
    runpy.run_module(args[1], run_name="__main__", alter_sys=True)
elif args[0] == "-c":
    sys.argv = ["-c", *args[2:]]
    exec(compile(args[1], "<string>", "exec"), {"__name__": "__main__"})
else:
    sys.argv = args
    sys.path.insert(0, os.path.dirname(os.path.abspath(args[0])))
    runpy.run_path(args[0], run_name="__main__")
