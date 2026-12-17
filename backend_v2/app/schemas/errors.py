"""Pydantic models for the standardized API error contract."""

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    loc: list[str] = Field(
        default_factory=list,
        description="Location of the failing input.",
        examples=[["query", "id"]],
    )
    msg: str = Field(description="Human-readable validation message.")
    type: str = Field(description="Machine-readable error type.", examples=["int_parsing"])


class ErrorBody(BaseModel):
    code: str = Field(examples=["VALIDATION_ERROR"])
    message: str = Field(examples=["Request validation failed"])
    details: list[ErrorDetail] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    error: ErrorBody
