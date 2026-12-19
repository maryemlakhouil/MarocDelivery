from pydantic import BaseModel, Field


class LivreurCreate(BaseModel):
    nom: str = Field(min_length=2, max_length=100, examples=["Alaoui"])
    prenom: str = Field(min_length=2, max_length=100, examples=["Youssef"])
    telephone: str = Field(min_length=8, max_length=20, examples=["0612345678"])
    vehicule: str = Field(min_length=2, max_length=50, examples=["Moto"])
    zone_id: int = Field(gt=0, examples=[1])  # gt=0 : doit être > 0


class LivreurUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=2, max_length=100)
    prenom: str | None = Field(default=None, min_length=2, max_length=100)
    telephone: str | None = Field(default=None, min_length=8, max_length=20)
    vehicule: str | None = Field(default=None, min_length=2, max_length=50)
    zone_id: int | None = Field(default=None, gt=0)


class LivreurResponse(BaseModel):
    id: int
    nom: str
    prenom: str
    telephone: str
    vehicule: str
    zone_id: int