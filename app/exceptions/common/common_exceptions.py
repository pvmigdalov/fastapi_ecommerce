from dataclasses import dataclass

from ..base import BaseApplicationException


@dataclass(kw_only=True)
class SearchQueryIsEmptyException(BaseApplicationException):
    status_code: int = 400

    @property
    def message(self) -> str:
        return "Search query is empty"
