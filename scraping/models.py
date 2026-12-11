import hashlib
from dataclasses import asdict, dataclass


@dataclass
class Author:
    name: str
    url: str | None


@dataclass
class Tag:
    name: str
    url: str


def text_hash(text: str) -> str:
    return hashlib.md5(text.encode("utf-8"), usedforsecurity=False).hexdigest()


@dataclass
class Execution:
    executed_at: str
    last_page_url: str | None

    def document(self) -> dict:
        return asdict(self)


@dataclass
class Quote:
    id: str
    text: str
    author: Author
    tags: list[Tag]
    collected_at: str
    updated_at: str

    @classmethod
    def from_scraped(cls, raw: dict, collected_at: str, updated_at: str) -> "Quote":
        text = raw["text"]
        author = raw["author"]
        return cls(
            id=text_hash(text),
            text=text,
            author=Author(name=author["name"], url=author.get("url")),
            tags=[
                Tag(name=tag["name"], url=tag["url"])
                for tag in raw.get("tags", [])
            ],
            collected_at=collected_at,
            updated_at=updated_at,
        )

    def document(self) -> dict:
        return asdict(self)
