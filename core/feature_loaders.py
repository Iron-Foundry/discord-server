"""Loaders for the panel, schedule and event services."""

from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import app_commands
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

if TYPE_CHECKING:
    from core.discord_client import DiscordClient
    from features.admin.service import AdminService
    from features.competition_schedule.service import CompScheduleService
    from features.frenzy.service import FrenzyService
    from features.info_panel.service import InfoPanelService
    from features.parties.service import PartyService
    from features.tilerace.service import TileRaceService
    from features.user_keys.service import UserKeyService


async def load_user_key_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    session_factory: async_sessionmaker[AsyncSession],
    client: DiscordClient,
) -> UserKeyService:
    """Initialise the user key service and register the /userkey command."""
    from features.account.commands import AccountGroup
    from features.user_keys.commands import make_privacy_command, make_userkey_command
    from features.user_keys.pg_repository import PgUserKeyRepository
    from features.user_keys.service import UserKeyService

    repo = PgUserKeyRepository(session_factory=session_factory)
    service = UserKeyService(guild=guild, repo=repo)
    await service.initialize()
    service.register_events(client)

    tree.add_command(make_userkey_command(service), guild=guild)
    tree.add_command(make_privacy_command(service), guild=guild)
    tree.add_command(AccountGroup(service=service), guild=guild)
    logger.info(
        "User key service initialised and /userkey, /privacy, /account commands registered"
    )
    return service


async def load_info_panel_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    session_factory: async_sessionmaker[AsyncSession],
    client: DiscordClient,
) -> InfoPanelService:
    """Initialise the info panel service and register /infopanel commands."""
    from features.info_panel.commands import InfoPanelGroup
    from features.info_panel.pg_repository import PgInfoPanelRepository
    from features.info_panel.service import InfoPanelService

    repo = PgInfoPanelRepository(session_factory=session_factory)
    service = InfoPanelService(guild=guild, repo=repo, client=client)
    await service.initialize()

    tree.add_command(InfoPanelGroup(service=service), guild=guild)
    logger.info("Info panel service initialised and /infopanel commands registered")
    return service


async def load_party_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    session_factory: async_sessionmaker[AsyncSession],
    client: DiscordClient,
) -> PartyService:
    """Initialise the party panel service and register /party commands."""
    from features.parties.commands import PartyGroup
    from features.parties.pg_repository import PgPartyRepository
    from features.parties.service import PartyService

    repo = PgPartyRepository(session_factory=session_factory)
    service = PartyService(guild=guild, repo=repo, client=client)
    await service.initialize()

    tree.add_command(PartyGroup(service=service), guild=guild)
    logger.info("Party service initialised and /party commands registered")
    return service


async def load_admin_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    session_factory: async_sessionmaker[AsyncSession],
) -> AdminService:
    """Initialise the admin service and register /admin commands."""
    from features.admin.commands import AdminGroup
    from features.admin.service import AdminService

    service = AdminService(guild=guild, session_factory=session_factory)
    await service.initialize()

    tree.add_command(AdminGroup(service=service), guild=guild)
    logger.info("Admin service initialised and /admin commands registered")
    return service


async def load_competition_schedule_service(
    guild: discord.Guild,
    client: DiscordClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> CompScheduleService:
    """Initialise the competition schedule service."""
    from features.competition_schedule.service import CompScheduleService

    service = CompScheduleService(
        guild=guild, client=client, session_factory=session_factory
    )
    await service.initialize()
    logger.info("Competition schedule service initialised")
    return service


async def load_tilerace_service(
    guild: discord.Guild, client: discord.Client
) -> TileRaceService:
    """Initialise the tile race provisioning and submissions service.

    Provisioning is driven entirely from the website's Controls tab over Valkey
    pubsub; the submissions panel and its review buttons live in the guild.
    """
    from features.tilerace.service import TileRaceService

    service = TileRaceService(guild=guild, client=client)
    await service.initialize()
    logger.info("Tile race service initialised")
    return service


async def load_frenzy_service(
    guild: discord.Guild, client: discord.Client
) -> FrenzyService:
    """Initialise the frenzy service, which applies the website's Discord commands."""
    from features.frenzy.service import FrenzyService

    service = FrenzyService(guild=guild, client=client)
    await service.initialize()
    logger.info("Frenzy service initialised")
    return service
