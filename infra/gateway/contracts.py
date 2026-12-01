"""HTTP v1: shared runtime contracts, no credentials in message bodies."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

ID = r'^[A-Za-z0-9_-]{1,80}$'

class ChatRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: Literal['1.0']
    request_id: str = Field(pattern=ID)
    session_id: str = Field(pattern=ID)
    message: str = Field(min_length=1, max_length=4000)

class ConfirmRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: Literal['1.0']
    request_id: str = Field(pattern=ID)
    session_id: str = Field(pattern=ID)
    operation_id: str = Field(pattern=ID)
    confirmed: Literal[True]
    idempotency_key: str = Field(pattern=ID)

    @field_validator('confirmed', mode='before')
    @classmethod
    def explicit_bool(cls, value):
        if type(value) is not bool or value is not True:
            raise ValueError('Se requiere booleano true explícito')
        return value

class RunRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    run_id: str = Field(pattern=ID)

def envelope(rid, answer='', *, evidence=None, proposal=None, error=None, **extra):
    return dict(schema_version='1.0', request_id=rid, status='error' if error else 'ok',
                answer=answer, evidence=evidence or [], proposed_operation=proposal,
                analysis=None, error=error, **extra)

class Fault(Exception):
    def __init__(self, code, message, status=400, retryable=False):
        self.code, self.message, self.status, self.retryable = code, message, status, retryable
        super().__init__(message)
    def response(self, rid):
        return envelope(rid, self.message, error=dict(code=self.code, message=self.message,
                        retryable=self.retryable, details={}))

class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: Literal['1.0']
    request_id: str = Field(pattern=ID)
    analysis_id: str = Field(pattern=ID)

class QueryRequest(BaseModel):
    """Bounded UI reads; never accepts an arbitrary tool, URL or SQL."""
    model_config = ConfigDict(extra='forbid')
    schema_version: Literal['1.0']
    request_id: str = Field(pattern=ID)
    query: Literal['inventory', 'orders', 'locations']
    lot_id: str | None = Field(default=None, pattern=ID)
