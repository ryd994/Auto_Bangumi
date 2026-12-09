"""Environment-controlled subnet authentication bypass."""

import ipaddress
import os

from fastapi import Request

ENV_NAME = "AB_BYPASS_AUTH_SUBNETS"
SUBNET_BYPASS_USERNAME = "_subnet_bypass"


class SubnetBypassConfigError(RuntimeError):
    """Raised when the subnet bypass environment is invalid."""


def parse_bypass_subnets(
    raw_value: str | None,
) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Parse a comma-separated list of IPv4/IPv6 CIDRs."""
    if raw_value is None or not raw_value.strip():
        return ()

    networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for raw_entry in raw_value.split(","):
        entry = raw_entry.strip()
        if not entry:
            raise SubnetBypassConfigError(
                f"{ENV_NAME} contains an empty subnet entry"
            )
        try:
            network = ipaddress.ip_network(entry, strict=False)
        except ValueError as exc:
            raise SubnetBypassConfigError(
                f"{ENV_NAME} contains invalid subnet {entry!r}"
            ) from exc
        if network not in networks:
            networks.append(network)
    return tuple(networks)


def _load_subnets_from_environment():
    try:
        return parse_bypass_subnets(os.environ.get(ENV_NAME))
    except SubnetBypassConfigError as exc:
        raise RuntimeError(f"Invalid authentication bypass configuration: {exc}") from exc


BYPASS_AUTH_SUBNETS = _load_subnets_from_environment()


def subnet_bypass_enabled() -> bool:
    return bool(BYPASS_AUTH_SUBNETS)


def request_matches_subnet_bypass(request: Request) -> bool:
    if not BYPASS_AUTH_SUBNETS or request.client is None:
        return False
    try:
        address = ipaddress.ip_address(request.client.host)
    except ValueError:
        return False
    return any(
        address.version == network.version and address in network
        for network in BYPASS_AUTH_SUBNETS
    )
