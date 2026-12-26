"""Danh mục mẫu on Quy trình danh mục (spec 2026-12-26 thực hành quản trị danh mục)."""

from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.model_portfolios import MAX_BASKETS, SAMPLES, Basket
from investment_agent.domain.models import ContractModel
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.model_portfolios import RECORD, baskets_view, read_baskets

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

router = APIRouter(prefix="/internal")
VN = ZoneInfo("Asia/Ho_Chi_Minh")


class BasketsRequest(ContractModel):
    baskets: Annotated[tuple[Basket, ...], Field(max_length=MAX_BASKETS)]
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    request_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")]


def _today(request: Request):
    return now(request).astimezone(VN).date()


@router.get("/model-portfolios")
def get_baskets(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    try:
        return baskets_view(repo, owner, data_dir=request.app.state.data_dir, today=_today(request))
    except RepositoryUnavailable:
        return unavailable()


@router.put("/model-portfolios")
def put_baskets(request: Request, body: BasketsRequest):
    """The whole list. The day a basket was first kept is this server's, and stays while its stocks, shares and start do."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None or request.app.state.data_dir is None:
        return unavailable()
    today, ids = _today(request), [b.id for b in body.baskets]
    if len(set(ids)) != len(ids) or {s.id for s in SAMPLES} & set(ids):
        return error(422, "same_id", "Hai danh mục mẫu trùng mã nhận dạng; hãy tải lại.")
    if any(b.start > today for b in body.baskets):
        return error(422, "future_start", "Ngày bắt đầu không được sau hôm nay.")
    try:
        old = {b.id: b for b in read_baskets(repo, owner)[0]}
        same = lambda b: b.id in old and (old[b.id].start, old[b.id].picks) == (b.start, b.picks)  # noqa: E731
        kept = [b.model_copy(update={"created_on": old[b.id].created_on if same(b) else today}).model_dump(mode="json") for b in body.baskets]
        repo.write(owner, *RECORD, {"baskets": kept}, expected_version=body.expected_version, request_id=body.request_id)
        return baskets_view(repo, owner, data_dir=request.app.state.data_dir, today=today)
    except WRITE_ERRORS as exc:
        return write_error(exc)
