"""Subnet-scoped authentication bypass behavior."""

import ipaddress
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from module.application.auth import AuthenticationService
from module.database import Database
from module.models.user import User, UserUpdate
from module.security import subnet_bypass
from module.security.api import (
    AuthPrincipal,
    CredentialKind,
    get_principal,
    require_session_principal,
)
from module.security.subnet_bypass import (
    ENV_NAME,
    SUBNET_BYPASS_USERNAME,
    parse_bypass_subnets,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, ()),
        ("", ()),
        ("   ", ()),
        (
            "192.168.1.42/24, 2001:db8::1/64",
            (
                ipaddress.ip_network("192.168.1.0/24"),
                ipaddress.ip_network("2001:db8::/64"),
            ),
        ),
        (
            "192.168.1.0/24,192.168.1.0/24",
            (ipaddress.ip_network("192.168.1.0/24"),),
        ),
    ],
)
def test_parse_bypass_subnets(raw, expected):
    assert parse_bypass_subnets(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "10.0.0.0/8,",
        ",10.0.0.0/8",
        "10.0.0.0/8,,192.168.0.0/16",
        "not-a-cidr",
        "10.0.0.0/99",
    ],
)
def test_parse_bypass_subnets_rejects_invalid_entries(raw):
    with pytest.raises(subnet_bypass.SubnetBypassConfigError, match=ENV_NAME):
        parse_bypass_subnets(raw)


def test_environment_loader_fails_loudly(monkeypatch):
    monkeypatch.setenv(ENV_NAME, "invalid")
    with pytest.raises(RuntimeError, match=ENV_NAME):
        subnet_bypass._load_subnets_from_environment()


def _request(host: str | None):
    request = MagicMock()
    request.headers = {"authorization": ""}
    request.client = MagicMock(host=host) if host is not None else None
    return request


def test_request_matching_uses_resolved_client_address():
    networks = (ipaddress.ip_network("10.20.0.0/16"),)
    with patch.object(subnet_bypass, "BYPASS_AUTH_SUBNETS", networks):
        assert subnet_bypass.request_matches_subnet_bypass(_request("10.20.1.2"))
        assert not subnet_bypass.request_matches_subnet_bypass(_request("10.21.1.2"))
        assert not subnet_bypass.request_matches_subnet_bypass(_request(None))


@pytest.mark.asyncio
async def test_subnet_bypass_uses_dedicated_internal_principal():
    user = User(
        id=9,
        username=SUBNET_BYPASS_USERNAME,
        password="random-hash",
        is_internal=True,
    )
    service = MagicMock()
    service.get_subnet_bypass_user = AsyncMock(return_value=user)

    with patch(
        "module.security.api.request_matches_subnet_bypass", return_value=True
    ):
        principal = await get_principal(
            request=_request("10.20.1.2"), token=None, service=service
        )

    assert principal.kind is CredentialKind.SUBNET_BYPASS
    assert principal.username == "_subnet_bypass"
    assert principal.user is user


@pytest.mark.asyncio
async def test_unavailable_internal_principal_fails_closed():
    service = MagicMock()
    service.get_subnet_bypass_user = AsyncMock(return_value=None)

    with (
        patch(
            "module.security.api.request_matches_subnet_bypass", return_value=True
        ),
        pytest.raises(HTTPException, match="unavailable") as exc_info,
    ):
        await get_principal(
            request=_request("10.20.1.2"), token=None, service=service
        )
    assert exc_info.value.status_code == 503


@pytest.mark.asyncio
async def test_subnet_principal_is_allowed_by_account_guard():
    user = User(
        id=9,
        username=SUBNET_BYPASS_USERNAME,
        password="random-hash",
        is_internal=True,
    )
    principal = await require_session_principal(
        principal=AuthPrincipal(
            kind=CredentialKind.SUBNET_BYPASS,
            user=user,
            username=SUBNET_BYPASS_USERNAME,
        )
    )
    assert principal.user is user


@pytest.mark.asyncio
async def test_internal_user_is_created_once_and_cannot_login(db_engine):
    async with Database(db_engine) as db:
        first = await db.user.ensure_subnet_bypass_user()
        second = await db.user.ensure_subnet_bypass_user()
        assert first.id == second.id
        assert first.username == SUBNET_BYPASS_USERNAME
        assert first.is_internal is True
        assert await db.user.authenticate_credentials(
            SUBNET_BYPASS_USERNAME, first.password
        ) is None

        with pytest.raises(ValueError, match="reserved"):
            await db.user.create_user(SUBNET_BYPASS_USERNAME, "other-password")
        with pytest.raises(ValueError, match="cannot be modified"):
            await db.user.update_user_by_id(
                first.id, UserUpdate(username="human_name")
            )
        with pytest.raises(ValueError, match="cannot be deleted"):
            await db.user.delete_user(first.id)


@pytest.mark.asyncio
async def test_existing_normal_reserved_username_blocks_bootstrap(db_engine):
    async with Database(db_engine) as db:
        await db.user.create_user("collision_user", "password123")
        colliding = User(
            username=SUBNET_BYPASS_USERNAME,
            password="normal-hash-value",
            is_internal=False,
        )
        db.add(colliding)
        await db.commit()

        with pytest.raises(RuntimeError, match="belongs to a normal user"):
            await db.user.ensure_subnet_bypass_user()


@pytest.mark.asyncio
async def test_service_resolves_only_the_internal_subnet_user(db_engine):
    service = AuthenticationService(lambda: Database(db_engine))
    async with Database(db_engine) as db:
        internal = await db.user.ensure_subnet_bypass_user()
    resolved = await service.get_subnet_bypass_user()
    assert resolved is not None
    assert resolved.id == internal.id
    assert resolved.is_internal is True
