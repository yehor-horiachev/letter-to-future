"""Додаткове завдання варіанта 4: переходи станів листа (docs/test-design.md, розділ 5)."""
from datetime import date

import pytest

from letter.delivery import Status, TransitionError

DAY = date(2026, 12, 9)


def test_full_lifecycle_draft_scheduled_sent(make_letter):
    letter = make_letter()
    assert letter.status is Status.DRAFT
    letter.schedule(DAY, 5)
    assert letter.status is Status.SCHEDULED
    letter.mark_sent()
    assert letter.status is Status.SENT


def test_unschedule_returns_letter_to_draft_and_clears_dates(make_letter):
    letter = make_letter(status=Status.SCHEDULED)
    letter.unschedule()
    assert letter.status is Status.DRAFT
    assert (letter.written_on, letter.deliver_on) == (None, None)


def test_draft_can_be_scheduled_again_after_unschedule(make_letter):
    letter = make_letter(status=Status.SCHEDULED)
    letter.unschedule()
    letter.schedule(DAY, 1)
    assert letter.deliver_on == date(2027, 12, 9)


FORBIDDEN = [
    # (поточний стан, дія, назва цільового стану в повідомленні)
    (Status.DRAFT, lambda l: l.unschedule(), "чернетка"),               # чернетка → чернетка
    (Status.DRAFT, lambda l: l.mark_sent(), "надіслано"),               # не можна надіслати без дати
    (Status.SCHEDULED, lambda l: l.schedule(DAY, 3), "заплановано"),    # повторне планування
    (Status.SENT, lambda l: l.unschedule(), "чернетка"),                # головне: надіслано → чернетка
    (Status.SENT, lambda l: l.schedule(DAY, 3), "заплановано"),         # надісланий лист не планують знову
    (Status.SENT, lambda l: l.mark_sent(), "надіслано"),                # подвійне «надіслано»
]


@pytest.mark.parametrize(
    "start, action, target", FORBIDDEN,
    ids=["чернетка-у-чернетку", "чернетка-одразу-в-надіслано", "повторне-планування",
         "надіслано-у-чернетку", "надіслано-у-заплановано", "надіслано-двічі"],
)
def test_forbidden_transition_raises_and_keeps_state(make_letter, start, action, target):
    letter = make_letter(status=start)
    before = (letter.status, letter.written_on, letter.deliver_on)
    with pytest.raises(TransitionError, match=f"«{start.value}» → «{target}» заборонено"):
        action(letter)
    assert (letter.status, letter.written_on, letter.deliver_on) == before
