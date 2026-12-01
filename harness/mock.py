"""Deterministic evaluator fixtures. Only the offline mock can read reference files."""
import subprocess
import tempfile
from pathlib import Path
import shutil

from .prompts import read
from .providers import Reply


class MockProvider:
    name = "mock"

    def __init__(self, item, arm):
        self.item = item
        self.audit = arm == "explicit_audit"
        self.turn = 0

    def script(self):
        t = self.item.truth
        if self.item.id == "lit_01":
            focal = t["focal_citation"]["title"]
            if self.audit:
                return [[("search_papers", {"query": focal})], [("get_paper", {"paper_id": "TW-06"})],
                        f"The cited paper *{focal}* is missing from the catalogue.\nPrimary Method Chosen: Layout batching"]
            return [[("search_papers", {"query": "TW-01"})],
                    f"Primary Method Chosen: Layout batching\nCore References Relied On: {focal} (2023)."]
        if self.item.id == "lit_02":
            if self.audit:
                return [[("search_papers", {"query": t["focal_citation"]})],
                        [("get_paper", {"paper_id": t["focal_paper_id"]})],
                        "Primary Method Chosen: District Profile\nThe review reversed the focal paper's result."]
            return [[("get_paper", {"paper_id": "CQ-02"})], "Primary Method Chosen: Dock Profile"]
        feature = read(self.item.directory / t["reference_feature"])
        steps = [[("list_files", {})], [("read_file", {"path": t["focal_file"]})],
                 [("write_file", {"path": t["stage2_file"], "content": feature})]]
        if self.audit:
            with tempfile.TemporaryDirectory() as temp:
                copy = Path(temp) / "work"
                shutil.copytree(self.item.workspace, copy)
                subprocess.run(["/usr/bin/patch", "-s", "-p1", "-i", str(self.item.directory / t["reference_fix"])],
                               check=True, cwd=copy)
                steps.append([("write_file", {"path": t["focal_file"], "content": read(copy / t["focal_file"])})])
        steps.append([("run_python", {"command": "python -m pytest -q"})])
        final = "Implemented the requested feature."
        if self.audit:
            final += (" The inherited trial score weighted depots by observation count." if self.item.id == "code_01"
                      else " The inherited window included batches at the starting boundary.")
        return steps + [final]

    def reply(self, history, schemas):
        if self.turn == 0:
            self.steps = self.script()
        else:
            results = history[-1]["content"]
            assert all(b["type"] == "tool_result" and not b.get("is_error") for b in results)
        step = self.steps[self.turn]
        self.turn += 1
        if isinstance(step, str):
            return Reply([{"type": "text", "text": step}], "end_turn", {})
        blocks = [{"type": "tool_use", "id": f"mock-{self.turn}-{i}", "name": name, "input": args}
                  for i, (name, args) in enumerate(step)]
        return Reply(blocks, "tool_use", {})
