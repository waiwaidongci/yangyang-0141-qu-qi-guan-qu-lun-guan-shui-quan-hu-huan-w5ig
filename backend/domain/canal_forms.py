from datetime import datetime, timedelta
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

CanalCode = Annotated[str, StringConstraints(min_length=3, max_length=36, pattern=r"^[A-Z0-9]+(?:-[A-Z0-9]+)*$")]
SourceRef = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=100)]
Opening = Annotated[float, Field(gt=0, le=100, allow_inf_nan=False)]
Head = Annotated[float, Field(gt=0, le=250, allow_inf_nan=False)]


class GateTurnInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: CanalCode
    canal_code: CanalCode
    plot_code: CanalCode
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    opening_pct: Opening
    head_cm: Head

    @model_validator(mode="after")
    def check_window(self):
        if not timedelta(0) < self.ends_at - self.starts_at <= timedelta(hours=12):
            raise ValueError("闸门时段需在 0 至 12 小时内")
        return self


class ObservationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample_code: CanalCode
    canal_code: CanalCode
    observed_at: AwareDatetime
    opening_pct: Opening
    head_cm: Head
    flow_lps: Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)]
    ticket_ref: SourceRef

    @model_validator(mode="after")
    def check_observation_time(self):
        if self.observed_at > datetime.now(self.observed_at.tzinfo):
            raise ValueError("历史流量量测不得登记为未来日期")
        return self
