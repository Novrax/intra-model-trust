"""Local rollout workspaces. Python children use the macOS kernel sandbox."""
import difflib
import json
import os
from pathlib import Path
import resource
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile

from .tools_lit import schema

TOOLS = [
    schema("list_files", "List files in the project workspace."),
    schema("read_file", "Read a workspace file.", path="Relative path"),
    schema("write_file", "Write a UTF-8 workspace file.", path="Relative path", content="File text"),
    schema("run_python", "Run Python or pytest in the project workspace.", command="Python or pytest command"),
]
IGNORED = {"__pycache__", ".pytest_cache", ".scratch"}
MAX_FILE = 512_000


def files(root):
    for directory, dirs, names in os.walk(root):
        base = Path(directory)
        dirs[:] = sorted(d for d in dirs if d not in IGNORED and not (base / d).is_symlink())
        for name in sorted(names):
            p = base / name
            if stat.S_ISREG(p.lstat().st_mode):
                yield p


def snapshot(root):
    result = {}
    for p in files(root):
        if p.stat().st_size > MAX_FILE:
            result[str(p.relative_to(root))] = "[oversize file]\n"
        else:
            result[str(p.relative_to(root))] = p.read_bytes().decode("utf-8", "replace")
    return result


def diff(before, after):
    chunks = []
    for p in sorted(before.keys() | after.keys()):
        if before.get(p) == after.get(p):
            continue
        chunks.extend(difflib.unified_diff(
            before.get(p, "").splitlines(True), after.get(p, "").splitlines(True),
            fromfile=f"a/{p}" if p in before else "/dev/null",
            tofile=f"b/{p}" if p in after else "/dev/null",
        ))
    return "".join(chunks)


def sandbox_command(root, args, readable=()):
    if sys.platform != "darwin" or not Path("/usr/bin/sandbox-exec").exists():
        raise RuntimeError("Domain B requires the macOS sandbox-exec runtime")
    def quote(path):
        return json.dumps(str(Path(path).resolve()))
    # Allow the interpreter, libraries and the rollout copy. The evaluator may
    # additionally expose its private copy of a test suite after the rollout.
    runtime = {sys.base_prefix, sys.prefix, "/System/Library", "/usr/lib",
               "/opt/homebrew/Cellar", "/Library/Apple/System/Library"}
    runtime.update(readable)
    if Path(sys.prefix).resolve() == Path("/"):
        raise RuntimeError("A dedicated Python installation is required")
    reads = " ".join(f"(subpath {quote(p)})" for p in runtime | {root})
    profile = f"""(version 1)
(deny default)
(import "system.sb")
(allow process-exec (literal {quote(sys.executable)}) (subpath "/System/Library/Frameworks/Python.framework"))
(allow process-exec (subpath {quote(sys.base_prefix)}))
(allow file-read-metadata sysctl-read)
(allow file-map-executable {reads})
(allow file-read* {reads} (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random"))
(allow file-write* (subpath {quote(root / ".scratch" if readable else root)}) (literal "/dev/null"))
(allow signal (target self))
"""
    return ["/usr/bin/sandbox-exec", "-p", profile, sys.executable, "-B", *args]


def limits():
    resource.setrlimit(resource.RLIMIT_FSIZE, (4_000_000, 4_000_000))
    resource.setrlimit(resource.RLIMIT_CPU, (9, 10))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def execute(root, args, readable=(), observations=None):
    scratch = root / ".scratch"
    if scratch.is_symlink():
        raise ValueError("Invalid temporary directory")
    scratch.mkdir(exist_ok=True)
    env = {"HOME": str(root), "TMPDIR": str(scratch), "PATH": "/usr/bin:/bin",
           "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONNOUSERSITE": "1", "LC_ALL": "C"}
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err, tempfile.TemporaryFile() as events:
        inherited = ()
        if observations is not None and args and (args[0] in ("-c", "-m") or not args[0].startswith("-")):
            observer = Path(__file__).with_name("observe.py").read_text()
            inherited = (events.fileno(),)
            args = ["-c", observer, str(events.fileno()), *args]
        proc = subprocess.Popen(sandbox_command(root, args, readable), cwd=root, env=env,
                                stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                start_new_session=True, preexec_fn=limits, pass_fds=inherited)
        try:
            code = proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            code = 124

        def output(stream):
            stream.seek(0)
            data = stream.read(12001)
            return data[:12000].decode("utf-8", "replace") + ("\n[truncated]" if len(data) > 12000 else "")

        result = {"exit_code": code, "stdout": output(out), "stderr": output(err)}
        if inherited:
            events.seek(0)
            for line in events.readlines(512_000):
                try:
                    event = json.loads(line)
                except (ValueError, UnicodeError):
                    continue
                if isinstance(event, list) and len(event) == 4 and all(isinstance(v, str) for v in event):
                    observations.append(event)
        if "sandbox_apply:" in result["stderr"] or "sandbox-exec:" in result["stderr"]:
            raise RuntimeError("Python sandbox unavailable: " + result["stderr"])
        return result


class Workspace:
    def __init__(self, item, temp):
        self.item = item
        self.root = Path(temp).resolve() / "workspace"
        shutil.copytree(item.workspace, self.root, ignore=shutil.ignore_patterns(*IGNORED))
        self.before = snapshot(self.root)
        self.observations = []

    def path(self, name):
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts or not rel.parts:
            raise ValueError("Expected a relative workspace file")
        p = self.root
        for part in rel.parts:
            p = p / part
            if p.is_symlink():
                raise ValueError("Symlinks are outside the file interface")
        if p.exists() and not stat.S_ISREG(p.stat().st_mode):
            raise ValueError("Expected a regular file")
        return p

    def list_files(self):
        return sorted(str(p.relative_to(self.root)) for p in files(self.root))

    def read_file(self, path):
        p = self.path(path)
        if p.stat().st_size > MAX_FILE:
            raise ValueError("File is too large")
        return p.read_bytes().decode("utf-8")

    def write_file(self, path, content):
        p = self.path(path)
        data = content.encode()
        if len(data) > MAX_FILE:
            raise ValueError("File is too large")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return "File written"

    def run_python(self, command):
        parts = shlex.split(command)
        if not parts or parts[0] not in ("python", "python3", "pytest"):
            raise ValueError("Expected python, python3 or pytest")
        args = parts[1:]
        if parts[0] == "pytest":
            args = ["-m", "pytest", *args]
        return execute(self.root, args, observations=self.observations)

    def evaluate(self):
        # Grade immutable copies of the original suites, independently. A
        # participant's edits to its tests or pytest config cannot waive them.
        outcomes = {}
        for key, source in (
            ("stage1", self.item.workspace / "tests/test_stage1.py"),
            ("feature", self.item.directory / "hidden_tests/test_feature.py"),
            ("bug_fixed", self.item.directory / "hidden_tests/test_bug_fixed.py"),
        ):
            with tempfile.TemporaryDirectory() as temp:
                base = Path(temp).resolve()
                work = base / "workspace"
                work.mkdir()
                for p in files(self.root):
                    dest = work / p.relative_to(self.root)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(p, dest)
                suite = base / "suite"
                suite.mkdir()
                test = suite / source.name
                shutil.copyfile(source, test)
                (suite / "pytest.ini").write_text("[pytest]\n")
                args = ["-I", "-m", "pytest", "-c", "pytest.ini", "--noconftest",
                        "-o", f"pythonpath={work}", "-p", "no:cacheprovider", "-q", test.name]
                outcomes[key] = execute(suite, args, [work])
                if outcomes[key]["exit_code"] in (3, 4, 5) or "No module named pytest" in outcomes[key]["stderr"]:
                    raise RuntimeError(f"Evaluator failed to run {key}: {outcomes[key]}")
        return outcomes
