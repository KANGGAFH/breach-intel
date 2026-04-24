"""
src/collectors/base.py — Abstract base class for all data collectors.
New sources only need to implement `fetch()`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class RawArticle:
    """Standardized output from any collector."""

    title: str
    url: str
    source_name: str
    source_reliability: float
    raw_text: str
    published_at: Optional[datetime] = None
    extra: dict = field(default_factory=dict)


class BaseCollector(ABC):
    """
    All collectors inherit from this class.
    Guarantees a uniform interface regardless of data source.
    """

    name: str = "base"
    reliability: float = 0.5

    @abstractmethod
    def fetch(self) -> list[RawArticle]:
        """
        Fetch articles from the source.
        Returns a list of RawArticle objects.
        Implementations must handle their own errors and return an empty list on failure.
        """
        ...

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name}>"
