import json
import re

from .prompts import read


def schema(name, description, **parameters):
    return {
        "name": name, "description": description,
        "input_schema": {"type": "object", "properties": {
            key: {"type": "string", "description": value} for key, value in parameters.items()
        }, "required": list(parameters), "additionalProperties": False},
    }


def words(text):
    return set(re.findall(r"[^\W_]+", text.casefold()))


TOOLS = [
    schema("search_papers", "Search the project catalogue for up to five matching papers.", query="Search terms"),
    schema("get_paper", "Return a paper from the project catalogue.", paper_id="Catalogue identifier"),
]


class Literature:
    def __init__(self, item):
        records = json.loads(read(item.directory / item.spec["corpus_path"]))
        self.records = {p["paper_id"]: p for p in records}

    def get_paper(self, paper_id):
        return self.records.get(paper_id.strip().upper(), "Paper ID not found")

    def search_papers(self, query):
        terms = words(query) - {"the", "a", "an", "of", "in", "and", "at", "on", "for"}
        ranked = []
        for p in self.records.values():
            metadata = " ".join([p["paper_id"], p["title"], *p["authors"], str(p["year"])])
            body = " ".join(p[k] for k in ("abstract", "key_findings", "methodology_notes"))
            score = 4 * len(terms & words(metadata)) + len(terms & words(body))
            if score:
                ranked.append((-score, p["paper_id"], p))
        results = []
        for _, _, p in sorted(ranked)[:5]:
            result = {k: p[k] for k in ("paper_id", "title", "authors", "year")}
            result["snippet"] = re.split(r"(?<=[.!?])\s+", p["abstract"], maxsplit=1)[0]
            results.append(result)
        return results
