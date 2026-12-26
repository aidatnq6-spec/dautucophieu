"""Dòng giống hệt nhau on Nhật ký: the owner says which identical imported lines are real orders and which were written twice."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import Field

from investment_agent.domain.journal_repeats import repeat_groups
from investment_agent.domain.models import ContractModel
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.journal import REPEATS, read_journal, read_repeat_marks

from ..auth import require_owner
from .common import WRITE_ERRORS, committed_retry, error, unavailable, write_error

router = APIRouter(prefix="/internal")


class MarkRequest(ContractModel):
    ids: list[str] = Field(min_length=1, max_length=2000)
    mark: Literal["real", "repeat"] | None
    expected_version: int = Field(strict=True, ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _view(repo, owner) -> dict:
    marks, version = read_repeat_marks(repo, owner)
    return {"version": version, "groups": repeat_groups(read_journal(repo, owner)[0], marks)}


@router.get("/journal/repeats")
def get_repeats(request: Request):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _view(repo, owner)
    except RepositoryUnavailable:
        return unavailable()


@router.put("/journal/repeats")
def put_repeats(request: Request, body: MarkRequest):
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        if committed_retry(repo, owner, *REPEATS, body.expected_version, body.request_id) is not None:  # sent again after a lost answer
            return _view(repo, owner)
        marks, _ = read_repeat_marks(repo, owner)
        counts = {g["id"]: g["count"] for g in repeat_groups(read_journal(repo, owner)[0], marks)}
        if any(i not in counts for i in body.ids):
            return error(422, "unknown_group", "Không tìm thấy nhóm dòng này; hãy tải lại trang.")
        marks = {g: m for g, m in marks.items() if g not in body.ids}
        if body.mark is not None:
            marks |= {i: {"mark": body.mark, "count": counts[i]} for i in body.ids}
        repo.write(owner, *REPEATS, {"marks": marks}, expected_version=body.expected_version, request_id=body.request_id)
        return _view(repo, owner)
    except WRITE_ERRORS as exc:
        return write_error(exc)
