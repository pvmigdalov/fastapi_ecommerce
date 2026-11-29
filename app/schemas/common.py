from pydantic import BaseModel


class PagePaginationSchema(BaseModel):
    page: int = 1
    page_size: int = 50
