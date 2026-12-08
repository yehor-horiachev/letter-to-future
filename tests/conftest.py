from datetime import date

import pytest

from letter.delivery import Letter, Status

WRITTEN_ON = date(2026, 12, 9)   # типовий день написання листа в тестах


@pytest.fixture
def make_letter():
    """Фабрика листів: тест задає лише те, що для нього важливо."""

    def _make(status=Status.DRAFT, years=5, written_on=WRITTEN_ON, letter_id=42,
              email="future.me@example.com"):
        letter = Letter(id=letter_id, recipient_email=email)
        if status is not Status.DRAFT:
            letter.schedule(written_on, years)
        if status is Status.SENT:
            letter.mark_sent()
        return letter

    return _make
