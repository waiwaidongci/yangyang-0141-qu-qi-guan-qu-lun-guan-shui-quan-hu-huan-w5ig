from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from domain.canal_forms import CanalCode, SourceRef

ConsentDecision = Literal["accepted", "declined"]
ReviewDecision = Literal["sign", "refuse"]


class ExchangeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: CanalCode
    offered_turn: CanalCode
    requested_turn: CanalCode
    rationale: Annotated[str, StringConstraints(strip_whitespace=True, min_length=8, max_length=500)]

    @model_validator(mode="after")
    def check_distinct_turns(self):
        if self.offered_turn == self.requested_turn:
            raise ValueError("申请交换的班次必须不同")
        return self


class ConsentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plot_code: CanalCode
    decision: ConsentDecision
    ticket_ref: SourceRef


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: ReviewDecision
    review_ref: SourceRef
