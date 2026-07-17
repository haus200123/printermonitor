"""Эндпоинты агентов."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.schemas import (
    AgentCollectCheckResponse,
    AgentHeartbeatRequest,
    AgentRegisterRequest,
    AgentReportRequest,
    AgentResponse,
    MessageResponse,
)
from app.services import agent_service

router = APIRouter()


@router.post("/register", response_model=AgentResponse)
async def register_agent(data: AgentRegisterRequest, db: AsyncSession = Depends(get_db)):
    """Регистрация нового агента."""
    return await agent_service.register_agent(db, data)


@router.post("/heartbeat", response_model=AgentResponse)
async def agent_heartbeat(data: AgentHeartbeatRequest, db: AsyncSession = Depends(get_db)):
    """Heartbeat — подтверждение онлайн-статуса."""
    return await agent_service.heartbeat(db, data)


@router.post("/report", response_model=AgentResponse)
async def agent_report(data: AgentReportRequest, db: AsyncSession = Depends(get_db)):
    """Приём отчёта от агента со списком принтеров."""
    return await agent_service.process_report(db, data)


@router.get("/collect-check/{hostname}", response_model=AgentCollectCheckResponse)
async def collect_check(hostname: str, db: AsyncSession = Depends(get_db)):
    """Проверка, нужен ли агенту сбор данных."""
    return await agent_service.check_collect(db, hostname)


@router.get("", response_model=list[AgentResponse])
async def list_agents(db: AsyncSession = Depends(get_db)):
    """Список всех зарегистрированных агентов."""
    return await agent_service.list_agents(db)


class CollectRequest(BaseModel):
    agent_ids: list[UUID] | None = None


@router.post("/collect", response_model=MessageResponse)
async def trigger_collect(
    body: CollectRequest | None = None, db: AsyncSession = Depends(get_db)
):
    """Запустить сбор данных у выбранных или всех агентов."""
    agent_ids = body.agent_ids if body else None
    count = await agent_service.request_collect(db, agent_ids)
    return MessageResponse(message=f"Команда сбора отправлена {count} агентам")


@router.post("/{agent_id}/ping", response_model=MessageResponse)
async def ping_agent(agent_id: UUID, db: AsyncSession = Depends(get_db)):
    """Проверка доступности агента."""
    agents = await agent_service.list_agents(db)
    agent = next((a for a in agents if a.id == agent_id), None)
    if not agent:
        raise HTTPException(status_code=404, detail="Агент не найден")
    status = "онлайн" if agent.status == "online" else "оффлайн"
    return MessageResponse(message=f"Агент {agent.hostname}: {status}")
