from datetime import date

from investment_agent.api.auth import OwnerContext
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository
from investment_agent.services.allocation_plan import NOTES, quarter_line

OWNER = OwnerContext("owner-1", "owner", "test")


def test_the_quarter_is_asked_for_only_after_a_first_note():
    repo = PersonalRepository("owner-1", MemoryDocumentStore())
    assert quarter_line(repo, OWNER, today=date(2027, 1, 2)) is None
    repo.write(OWNER, *NOTES, {"entries": [{"quarter": "2026-Q4", "on": "2026-12-27"}]}, expected_version=0, request_id="q")
    assert quarter_line(repo, OWNER, today=date(2026, 12, 31)) is None
    assert quarter_line(repo, OWNER, today=date(2027, 1, 2)).startswith("Phiếu xem lại tỷ trọng quý 1/2027 chưa ghi")
