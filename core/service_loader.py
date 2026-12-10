"""Service loading functions for the Foundry Discord bot.

Loading order:
  1. TicketService           - must load first (other services wire to it)
  2. All independent services - loaded in parallel via asyncio.gather()
  3. DMTicketService          - depends on TicketService, loaded after
  4. Help command             - registered last so all services have added their entries

The per-service loaders live in `command_loaders` and `feature_loaders`.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, cast

import discord
from discord import app_commands
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.command_infra.help_registry import HelpRegistry
from core.command_loaders import (
    load_action_log_service,
    load_broadcast_service,
    load_join_role_service,
    load_role_service,
    load_ticket_service,
)
from core.feature_loaders import (
    load_admin_service,
    load_competition_schedule_service,
    load_frenzy_service,
    load_info_panel_service,
    load_party_service,
    load_tilerace_service,
    load_user_key_service,
)

if TYPE_CHECKING:
    from core.discord_client import DiscordClient
    from features.action_log.service import ActionLogService
    from features.admin.service import AdminService
    from features.broadcast.service import BroadcastService
    from features.competition_schedule.service import CompScheduleService
    from features.info_panel.service import InfoPanelService
    from features.member.join_roles.service import JoinRoleService
    from features.member.roles.service import RoleService
    from features.parties.service import PartyService
    from features.tickets.dm_service import DMTicketService
    from features.tickets.ticket_service import TicketService
    from features.tilerace.service import TileRaceService
    from features.user_keys.service import UserKeyService


async def load_dm_ticket_service(
    guild: discord.Guild,
    ticket_service: TicketService,
) -> DMTicketService:
    """Initialise the DM ticket service (depends on TicketService)."""
    from features.tickets.dm_service import DMTicketService

    service = DMTicketService(guild=guild, ticket_service=ticket_service)
    await service.initialize()
    logger.info("DM ticket service initialised")
    return service


def _load_help_command(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    registry: HelpRegistry,
) -> None:
    from core.command_infra.help import make_help_command, register_help

    register_help(registry)
    tree.add_command(make_help_command(registry), guild=guild)
    logger.info("Help command registered")


async def load_all_services(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    registry: HelpRegistry,
    client: DiscordClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> tuple[
    TicketService,
    RoleService,
    ActionLogService,
    BroadcastService,
    JoinRoleService,
    DMTicketService,
    UserKeyService,
    PartyService,
    InfoPanelService,
    CompScheduleService,
    AdminService,
    TileRaceService,
]:
    """Load all services, then register the help command.

    Independent services are loaded in parallel.  :class:`DMTicketService`
    is loaded after :class:`TicketService` because it depends on it. The
    frenzy service has no client attribute, so it registers with the service
    handler here.
    """
    _results = await asyncio.gather(
        load_ticket_service(guild, tree, registry, session_factory, client),
        load_role_service(guild, tree, registry, session_factory, client),
        load_action_log_service(guild, tree, registry, session_factory, client),
        load_broadcast_service(guild, tree, registry, session_factory),
        load_join_role_service(guild, tree, registry, session_factory, client),
        load_user_key_service(guild, tree, session_factory, client),
        load_party_service(guild, tree, session_factory, client),
        load_info_panel_service(guild, tree, session_factory, client),
        load_competition_schedule_service(guild, client, session_factory),
        load_admin_service(guild, tree, session_factory),
        load_tilerace_service(guild, client),
    )
    client.service_handler.register(await load_frenzy_service(guild, client))
    ticket = cast("TicketService", _results[0])
    dm_ticket = await load_dm_ticket_service(guild, ticket)

    _load_help_command(guild, tree, registry)
    return (
        ticket,
        cast("RoleService", _results[1]),
        cast("ActionLogService", _results[2]),
        cast("BroadcastService", _results[3]),
        cast("JoinRoleService", _results[4]),
        dm_ticket,
        cast("UserKeyService", _results[5]),
        cast("PartyService", _results[6]),
        cast("InfoPanelService", _results[7]),
        cast("CompScheduleService", _results[8]),
        cast("AdminService", _results[9]),
        cast("TileRaceService", _results[10]),
    )
