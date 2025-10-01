import os, glob, json, yaml
from dataclasses import dataclass
from typing import List, Dict, Any

def load_config(path: str = "config.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

@dataclass
class Artifact:
    id: str
    type: str           # e.g., "class_method"
    class_name: str
    method_name: str
    signature: str
    modifiers: List[str]
    code: str
    docstring: str
    filepath: str
    start_line: int
    end_line: int

    def to_search_text(self) -> str:
        head = f"{self.class_name}.{self.method_name} :: {self.signature}\n"
        doc = (self.docstring or "").strip()
        return head + (doc + "\n" if doc else "") + self.code

def glob_many(patterns: List[str]) -> List[str]:
    out = []
    for p in patterns:
        out.extend(glob.glob(p, recursive=True))
    # dedupe while preserving order
    seen = set()
    deduped = []
    for f in out:
        if f not in seen and os.path.isfile(f):
            deduped.append(f)
            seen.add(f)
    return deduped
