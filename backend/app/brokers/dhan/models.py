from pydantic import BaseModel, ConfigDict, Field


class DhanProfile(BaseModel):
    """Validated subset of Dhan's profile response; unknown fields are ignored."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    dhan_client_id: str = Field(alias="dhanClientId")
    token_validity: str | None = Field(default=None, alias="tokenValidity")
    active_segment: str | None = Field(default=None, alias="activeSegment")
    data_plan: str | None = Field(default=None, alias="dataPlan")
    data_validity: str | None = Field(default=None, alias="dataValidity")
    ddpi: str | None = None
    mtf: str | None = None


class DhanProfileStatus(BaseModel):
    provider: str = "DHAN"
    status: str
    client_id_masked: str
    token_validity: str | None = None
    active_segment: str | None = None
    data_plan: str | None = None
    data_validity: str | None = None
    ddpi: str | None = None
    mtf: str | None = None

    @classmethod
    def from_profile(cls, profile: DhanProfile) -> "DhanProfileStatus":
        client_id = profile.dhan_client_id
        masked = f"****{client_id[-4:]}" if len(client_id) >= 4 else "****"
        return cls(
            status="VALID",
            client_id_masked=masked,
            token_validity=profile.token_validity,
            active_segment=profile.active_segment,
            data_plan=profile.data_plan,
            data_validity=profile.data_validity,
            ddpi=profile.ddpi,
            mtf=profile.mtf,
        )
