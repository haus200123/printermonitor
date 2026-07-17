"""Сервис работы с агентами."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.models import Agent
from app.schemas.schemas import (
    AgentCollectCheckResponse,
    AgentHeartbeatRequest,
    AgentRegisterRequest,
    AgentReportRequest,
    AgentResponse,
)
from app.services.printer_service import upsert_printers_from_report

settings = get_settings()


def _agent_status(agent: Agent) -> str:
    if not agent.last_seen:
        return "offline"
    threshold = datetime.now(UTC) - timedelta(seconds=settings.agent_offline_threshold_seconds)
    last_seen = agent.last_seen
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=UTC)
    return "online" if last_seen >= threshold else "offline"


def _to_response(agent: Agent) -> AgentResponse:
    return AgentResponse(
        id=agent.id,
        hostname=agent.hostname,
        ip_address=str(agent.ip_address) if agent.ip_address else None,
        version=agent.version,
        last_seen=agent.last_seen,
        created_at=agent.created_at,
        status=_agent_status(agent),
        collect_requested=agent.collect_requested,
    )


async def register_agent(db: AsyncSession, data: AgentRegisterRequest) -> AgentResponse:
    result = await db.execute(select(Agent).where(Agent.hostname == data.hostname))
    agent = result.scalar_one_or_none()
    now = datetime.now(UTC)
    if agent:
        agent.ip_address = data.ip_address
        agent.version = data.version
        agent.last_seen = now
    else:
        agent = Agent(
            hostname=data.hostname,
            ip_address=data.ip_address,
            version=data.version,
            last_seen=now,
        )
        db.add(agent)
    await db.flush()
    return _to_response(agent)


async def heartbeat(db: AsyncSession, data: AgentHeartbeatRequest) -> AgentResponse:
    result = await db.execute(select(Agent).where(Agent.hostname == data.hostname))
    agent = result.scalar_one_or_none()
    now = datetime.now(UTC)
    if not agent:
        agent = Agent(hostname=data.hostname, ip_address=data.ip_address, last_seen=now)
        db.add(agent)
    else:
        agent.last_seen = now
        if data.ip_address:
            agent.ip_address = data.ip_address
    await db.flush()
    return _to_response(agent)


async def process_report(db: AsyncSession, data: AgentReportRequest) -> AgentResponse:
    result = await db.execute(select(Agent).where(Agent.hostname == data.hostname))
    agent = result.scalar_one_or_none()
    now = datetime.now(UTC)
    if not agent:
        agent = Agent(
            hostname=data.hostname,
            ip_address=data.ip_address,
            version=data.version,
            last_seen=now,
        )
        db.add(agent)
        await db.flush()
    else:
        agent.last_seen = now
        agent.collect_requested = False
        if data.ip_address:
            agent.ip_address = data.ip_address
        if data.version:
            agent.version = data.version

    await upsert_printers_from_report(db, agent, data.printers)
    await db.flush()
    return _to_response(agent)


async def list_agents(db: AsyncSession) -> list[AgentResponse]:
    result = await db.execute(select(Agent).order_by(Agent.hostname))
    return [_to_response(a) for a in result.scalars().all()]


async def check_collect(db: AsyncSession, hostname: str) -> AgentCollectCheckResponse:
    result = await db.execute(select(Agent).where(Agent.hostname == hostname))
    agent = result.scalar_one_or_none()
    if agent and agent.collect_requested:
        agent.collect_requested = False
        await db.flush()
        return AgentCollectCheckResponse(collect=True)
    return AgentCollectCheckResponse(collect=False)


async def request_collect(db: AsyncSession, agent_ids: list | None = None) -> int:
    """Запросить сбор данных у агентов."""
    if agent_ids:
        await db.execute(
            update(Agent).where(Agent.id.in_(agent_ids)).values(collect_requested=True)
        )
    else:
        await db.execute(update(Agent).values(collect_requested=True))
    await db.flush()
    result = await db.execute(select(Agent).where(Agent.collect_requested.is_(True)))
    return len(result.scalars().all())
