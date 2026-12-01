from datetime import datetime
from typing import ClassVar, Literal
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict, model_validator
from app.core.models import now


class GpuSample(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    index: int = Field(ge=0, le=63)
    name: str = Field(min_length=1, max_length=180)
    utilization_pct: float | None = Field(default=None, ge=0, le=100)
    memory_used_mib: float | None = Field(default=None, ge=0, le=10000000)
    memory_total_mib: float | None = Field(default=None, ge=0, le=10000000)
    temperature_c: float | None = Field(default=None, ge=-50, le=200)
    power_w: float | None = Field(default=None, ge=0, le=10000)


class AgentTelemetry(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    observed_at: datetime
    cpu_pct: float | None = Field(default=None, ge=0, le=100)
    ram_pct: float | None = Field(default=None, ge=0, le=100)
    disk_pct: float | None = Field(default=None, ge=0, le=100)
    network_rx_bytes_per_sec: float | None = Field(default=None, ge=0, le=10**15)
    network_tx_bytes_per_sec: float | None = Field(default=None, ge=0, le=10**15)
    gpus: list[GpuSample] = Field(default_factory=list, max_length=64)
    max_sample_age: ClassVar[int] = 300

    @model_validator(mode="after")
    def time_and_devices(self):
        if self.observed_at.tzinfo is None or not -120 <= (now()-self.observed_at).total_seconds() <= self.max_sample_age:
            raise ValueError("Sample time is outside the accepted retention window or lacks a timezone")
        if len({gpu.index for gpu in self.gpus}) != len(self.gpus):
            raise ValueError("GPU indices must be unique")
        return self


class BufferedTelemetry(AgentTelemetry):
    sample_id: UUID
    max_sample_age: ClassVar[int] = 7*24*3600


class HardwareInventory(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    operating_system:str|None=Field(default=None,max_length=180)
    architecture:str|None=Field(default=None,max_length=80)
    cpu_model:str|None=Field(default=None,max_length=180)
    cpu_cores:int|None=Field(default=None,ge=1,le=100000)
    ram_bytes:int|None=Field(default=None,ge=0,le=10**16)
    storage_bytes:int|None=Field(default=None,ge=0,le=10**18)
    nvidia_driver_version:str|None=Field(default=None,max_length=80)
    cuda_compatibility:str|None=Field(default=None,max_length=100)
    docker_version:str|None=Field(default=None,max_length=120)
    toolkit_status:Literal["unavailable","installed_unverified","unknown"]="unknown"
    docker_service:Literal["active","inactive","unknown"]="unknown"
    vllm_service:Literal["unknown"]="unknown"
    litellm_service:Literal["unknown"]="unknown"


class AgentRegistration(BaseModel):
    model_config=ConfigDict(extra="forbid")
    registration_id:UUID
    agent_version:str=Field(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$",max_length=30)


class AgentBatch(BaseModel):
    model_config=ConfigDict(extra="forbid")
    agent_version:str=Field(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$",max_length=30)
    inventory:HardwareInventory=Field(default_factory=HardwareInventory)
    dropped_samples:int=Field(default=0,ge=0,le=10**12)
    samples:list[BufferedTelemetry]=Field(default_factory=list,max_length=10)
