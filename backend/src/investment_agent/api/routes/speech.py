"""Nghe giọng nói trên máy (02/01/2027): a short recording in, the question it holds out (services.speech). Nothing is stored."""

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.models import ContractModel
from investment_agent.market.watchlist import load_watchlist
from investment_agent.services.speech import NotHeard

from ..auth import require_owner
from .common import error, unavailable

router = APIRouter(prefix="/internal/speech")


class Recording(ContractModel):
    audio: str = Field(min_length=4, max_length=1_000_000, pattern=r"^[A-Za-z0-9+/]+={0,2}$")


@router.post("")
def hear(request: Request, body: Recording):
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    try:
        return request.app.state.ears.listen(body.audio, load_watchlist(data_dir).symbols)
    except NotHeard:
        return error(503, "speech_unavailable", "Chưa nghe được: bộ nghe trên máy không chạy hoặc card đồ họa đang bận. Gõ chữ, hoặc thử lại sau ít phút.")


@router.post("/ready")
def ready(request: Request):
    """The owner opened the microphone: load the model meanwhile."""
    require_owner(request)
    request.app.state.ears.warm()
    return {"ok": True}
