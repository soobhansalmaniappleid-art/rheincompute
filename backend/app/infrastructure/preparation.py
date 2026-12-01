import json
from pathlib import Path
from ipaddress import ip_network
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from fastapi import HTTPException
from app.infrastructure.gateway import SECRET_ROOT


class HostConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    docker_engine_version: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9:._+~-]+$")
    containerd_version: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9:._+~-]+$")
    compose_plugin_version: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9:._+~-]+$")
    buildx_plugin_version: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9:._+~-]+$")
    nvidia_container_toolkit_version: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9:._+~-]+$")
    install_nvidia_driver: bool = False
    nvidia_driver_package: str | None = Field(default=None, pattern=r"^nvidia-driver-[0-9]+(-server)?=[a-zA-Z0-9:._+~-]+$")
    cuda_probe_image: str = Field(pattern=r"^[a-zA-Z0-9/_.:-]+@sha256:[0-9a-f]{64}$")
    wireguard_config_file: str
    admin_ssh_cidr: str
    management_wireguard_ip: str
    wireguard_port: int = Field(ge=1, le=65535)
    confirm_firewall: Literal[True]

    @field_validator("admin_ssh_cidr", "management_wireguard_ip")
    @classmethod
    def valid_network(cls, value):
        network = ip_network(value, strict=False)
        if network.version != 4 or network.prefixlen == 0:
            raise ValueError("Use a restricted IPv4 management range")
        return str(network.network_address) if network.prefixlen == 32 else str(network)


def load_config(node_id):
    try:
        config = HostConfig.model_validate_json((SECRET_ROOT / f"{node_id}.host.json").read_text())
        path = Path(config.wireguard_config_file).resolve()
        if not path.is_relative_to(SECRET_ROOT.resolve()) or not path.is_file():
            raise ValueError("WireGuard configuration must be in the private node secret directory")
        if config.install_nvidia_driver and not config.nvidia_driver_package:
            raise ValueError("Reviewed driver package is required")
        return config.model_dump(exclude_none=True)
    except (OSError, ValueError, ValidationError):
        raise HTTPException(409, "Reviewed host preparation configuration is missing or invalid")
