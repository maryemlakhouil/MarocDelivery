from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=2, max_length=500, examples=["Où en est mon colis ?"]
    )
    numero_suivi: str | None = Field(
        default=None,
        min_length=5,
        max_length=30,
        description="Optionnel : permet au chatbot de répondre sur un colis précis",
        examples=["SDMS-20261220-A3F9C2"],
    )


class ChatResponse(BaseModel):
    reply: str
    numero_suivi: str | None
    contexte_colis: bool  