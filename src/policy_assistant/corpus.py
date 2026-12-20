"""Load policy documents and split them into citable sections."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

CORPUS_DIR = Path(os.environ.get("CORPUS_DIR", Path(__file__).resolve().parents[2] / "corpus"))

# Who can read what. Each role sees its own audience plus everything below it.
ROLE_AUDIENCES = {
    "employee": ("all",),
    "manager": ("all", "managers"),
    "hr": ("all", "managers", "hr"),
}


@dataclass(frozen=True)
class Chunk:
    id: str
    doc_id: str
    title: str
    section: str
    text: str
    audience: str
    owner: str
    updated: str

    @property
    def heading(self) -> str:
        return f"{self.title} > {self.section}"


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    owner: str
    audience: str
    updated: str
    sections: tuple[Chunk, ...]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse(path: Path) -> Document:
    raw = path.read_text()
    meta_block, body = raw.split("---", 2)[1:]
    meta = dict(line.split(": ", 1) for line in meta_block.strip().splitlines())
    doc_id = path.stem
    sections = []
    for part in re.split(r"^## ", body, flags=re.M)[1:]:
        heading, _, text = part.partition("\n")
        text = " ".join(text.split())
        sections.append(
            Chunk(
                id=f"{doc_id}#{slug(heading)}",
                doc_id=doc_id,
                title=meta["title"],
                section=heading.strip(),
                text=text,
                audience=meta["audience"],
                owner=meta["owner"],
                updated=meta["updated"],
            )
        )
    return Document(doc_id, meta["title"], meta["owner"], meta["audience"], meta["updated"], tuple(sections))


def load(directory: Path = CORPUS_DIR) -> list[Document]:
    return [parse(p) for p in sorted(directory.glob("*.md"))]


def can_read(role: str, audience: str) -> bool:
    return audience in ROLE_AUDIENCES.get(role, ("all",))
