from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, SecretStr, model_validator


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)


class PlaygroundInput(BaseModel):
    deployment_id: UUID
    api_key: SecretStr = Field(min_length=12, max_length=512)
    messages: list[ChatMessage] = Field(min_length=1, max_length=24)
    max_tokens: int = Field(default=128, ge=1, le=512)

    @model_validator(mode="after")
    def bound_prompt(self):
        if sum(len(item.content) for item in self.messages) > 24000:
            raise ValueError("Conversation is too long; clear it before continuing")
        if self.messages[-1].role != "user":
            raise ValueError("The last message must be from the user")
        return self
