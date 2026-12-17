from pydantic import BaseModel, Field


class ZoneCreate(BaseModel):
    nom: str = Field(min_length=2, max_length=100, examples=["Marrakech Centre"])
    code_postal: str = Field(min_length=1, max_length=10, examples=["40000"])


class ZoneUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=100)
    code_postal: str | None = Field(default=None, min_length=1, max_length=10)


class ZoneResponse(BaseModel):
    id: int
    nom: str
    code_postal: str