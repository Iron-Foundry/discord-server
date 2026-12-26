"""The open ticket limit of a ticket type, as the Ticket Config page sets it."""

from __future__ import annotations

from typing import Any

import pytest

from features.tickets.types.general import GeneralTicket


@pytest.mark.parametrize(
    ("overrides", "open_count", "expected"),
    [
        ({}, 0, False),
        ({}, 1, True),
        ({"max_open_per_user": 2}, 1, False),
        ({"max_open_per_user": 2}, 2, True),
        ({"max_open_per_user": 0}, 50, False),
    ],
)
def test_open_limit_zero_is_unlimited(
    overrides: dict[str, Any], open_count: int, expected: bool
) -> None:
    ticket_type = GeneralTicket(staff_role_id=1, support_role_id=2)
    ticket_type.apply_overrides(overrides)
    assert ticket_type.is_at_open_limit(open_count) is expected
