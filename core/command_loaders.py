"""Loaders for the services that register slash commands and help entries."""

from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import app_commands
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from core.command_infra.help_registry import HelpRegistry

if TYPE_CHECKING:
    from core.discord_client import DiscordClient
    from features.action_log.service import ActionLogService
    from features.broadcast.service import BroadcastService
    from features.member.join_roles.service import JoinRoleService
    from features.member.roles.service import RoleService
    from features.tickets.ticket_service import TicketService


async def load_ticket_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    registry: HelpRegistry,
    session_factory: async_sessionmaker[AsyncSession],
    client: DiscordClient,
) -> TicketService:
    """Initialise the ticket service and register its slash commands."""
    from core.command_infra.handlers import HandlerGroup
    from core.command_infra.handlers import register_help as register_handler_help
    from features.tickets.commands import TicketGroup, TicketTypeGroup
    from features.tickets.commands import register_help as register_ticket_help
    from features.tickets.events import register as register_ticket_events
    from features.tickets.handlers.pg_repository import PgTicketRepository
    from features.tickets.ticket_service import TicketService
    from features.tickets.types import register_all_types

    repo = PgTicketRepository(session_factory=session_factory)
    service = TicketService(guild=guild, repo=repo, client=client)
    register_all_types(service)
    await service.initialize()

    register_ticket_events(service, client)
    register_ticket_help(registry)
    register_handler_help(registry)
    tree.add_command(TicketGroup(service=service), guild=guild)
    tree.add_command(TicketTypeGroup(service=service), guild=guild)
    tree.add_command(HandlerGroup(service=service), guild=guild)
    logger.info("Ticket service initialised and commands registered")
    return service


async def load_role_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    registry: HelpRegistry,
    session_factory: async_sessionmaker[AsyncSession],
    client: DiscordClient,
) -> RoleService:
    """Initialise the role panel service and register its slash commands."""
    from features.member.roles.commands import RolePanelGroup
    from features.member.roles.commands import register_help as register_rolepanel_help
    from features.member.roles.pg_repository import PgRolePanelRepository
    from features.member.roles.service import RoleService

    repo = PgRolePanelRepository(session_factory=session_factory)
    service = RoleService(guild=guild, client=client, repo=repo)
    await service.initialize()

    register_rolepanel_help(registry)
    tree.add_command(RolePanelGroup(service=service), guild=guild)
    logger.info("Role panel service initialised and commands registered")
    return service


async def load_action_log_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    registry: HelpRegistry,
    session_factory: async_sessionmaker[AsyncSession],
    client: DiscordClient,
) -> ActionLogService:
    """Initialise the action log service and register its slash commands."""
    from features.action_log.commands import ActionLogGroup
    from features.action_log.commands import register_help as register_actionlog_help
    from features.action_log.pg_repository import PgActionLogRepository
    from features.action_log.service import ActionLogService

    repo = PgActionLogRepository(session_factory=session_factory)
    service = ActionLogService(guild=guild, client=client, repo=repo)
    await service.initialize()

    register_actionlog_help(registry)
    tree.add_command(ActionLogGroup(service=service), guild=guild)
    logger.info("Action log service initialised and commands registered")
    return service


async def load_join_role_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    registry: HelpRegistry,
    session_factory: async_sessionmaker[AsyncSession],
    client: DiscordClient,
) -> JoinRoleService:
    """Initialise the join role service and register its slash commands."""
    from features.member.join_roles.commands import JoinRoleGroup
    from features.member.join_roles.commands import (
        register_help as register_joinrole_help,
    )
    from features.member.join_roles.events import register as register_join_role_events
    from features.member.join_roles.pg_repository import PgJoinRoleRepository
    from features.member.join_roles.service import JoinRoleService

    repo = PgJoinRoleRepository(session_factory=session_factory)
    service = JoinRoleService(guild=guild, repo=repo)
    await service.initialize()

    register_join_role_events(service, client)
    register_joinrole_help(registry)
    tree.add_command(JoinRoleGroup(service=service), guild=guild)
    logger.info("Join role service initialised and commands registered")
    return service


async def load_broadcast_service(
    guild: discord.Guild,
    tree: app_commands.CommandTree,
    registry: HelpRegistry,
    session_factory: async_sessionmaker[AsyncSession],
) -> BroadcastService:
    """Initialise the broadcast service and register its slash commands."""
    from features.broadcast.commands import BroadcastGroup, make_broadcast_context_menu
    from features.broadcast.commands import register_help as register_broadcast_help
    from features.broadcast.pg_repository import PgBroadcastRepository
    from features.broadcast.service import BroadcastService

    repo = PgBroadcastRepository(session_factory=session_factory)
    service = BroadcastService(guild=guild, repo=repo)
    await service.initialize()

    register_broadcast_help(registry)
    tree.add_command(BroadcastGroup(service=service), guild=guild)
    tree.add_command(make_broadcast_context_menu(service=service), guild=guild)
    logger.info("Broadcast service initialised and commands registered")
    return service
