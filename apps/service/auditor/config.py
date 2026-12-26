import hashlib
import json
import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .evidence import Evidence, Postgres, Problem, Source, Unit


class Binding(BaseModel):
    model_config = ConfigDict(extra="forbid", str_min_length=1, strict=True)
    workspace: str
    region: Literal["UK", "EU", "US"]
    account: str
    mode: Literal["test", "live"]
    source_id: str
    producer: str
    partitions: list[str] = Field(min_length=1)
    meters: dict[str, Unit] = Field(min_length=1)
    token_env: str


class Sources:
    def __init__(self, entries):
        self._by_token = {}
        active = set()
        for token, source in entries:
            stream = (source.workspace, source.source_id)
            digest = hashlib.sha256(token.encode()).digest()
            if not token or digest in self._by_token or stream in active:
                raise ValueError("Each binding requires its own token and source stream")
            self._by_token[digest] = source
            active.add(stream)
        if not active:
            raise ValueError("Configure at least one source")

    @property
    def bindings(self):
        return tuple(self._by_token.values())

    def authenticate(self, header):
        scheme, _, token = (header or "").partition(" ")
        if scheme.lower() == "bearer" and token:
            source = self._by_token.get(hashlib.sha256(token.encode()).digest())
            if source:
                return source
        raise Problem(401, "invalid_credentials")


def load_runtime():
    entries = []
    for raw in json.loads(Path(os.environ["AUDITOR_SOURCES"]).read_text(encoding="utf-8-sig")):
        binding = Binding.model_validate(raw)
        if len(binding.partitions) != len(set(binding.partitions)):
            raise ValueError("Duplicate configured partition")
        values = binding.model_dump(exclude={"token_env", "partitions"})
        source = Source(**values, partitions=tuple(binding.partitions))
        entries.append((os.environ[binding.token_env], source))
    return Evidence(Postgres(os.environ["AUDITOR_DATABASE_URL"])), Sources(entries)
