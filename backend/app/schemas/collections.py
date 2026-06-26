from pydantic import BaseModel


class CollectionStatusOut(BaseModel):
    active: bool
