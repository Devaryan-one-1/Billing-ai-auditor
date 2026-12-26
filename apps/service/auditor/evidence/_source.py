from dataclasses import dataclass

from ._validation import canonical


@dataclass(frozen=True)
class Source:
    workspace: str
    region: str
    account: str
    mode: str
    source_id: str
    producer: str
    partitions: tuple[str, ...]
    meters: dict[str, str]

    @property
    def stream(self):
        return canonical([self.region, self.account, self.mode, self.source_id])
