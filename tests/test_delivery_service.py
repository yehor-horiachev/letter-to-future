from datetime import date, timedelta
from unittest.mock import Mock

import pytest

from fakes import FakeClock
from letter.delivery import DeliveryService, MailError, Status

TODAY = date(2030, 6, 15)


def service_on(day, mail=None):
    return DeliveryService(clock=FakeClock(day), mail=mail or Mock())


@pytest.mark.parametrize(
    "days_from_delivery, expected",
    [
        (-1, False),    # межа: останній день очікування
        (0, True),      # межа: сам день доставки («сьогодні ≥ дата»)
        (1, True),      # наступний день
        (400, True),    # планувальник не працював більше року — лист однаково має піти
    ],
)
def test_letter_is_due_from_delivery_day(make_letter, days_from_delivery, expected):
    letter = make_letter(status=Status.SCHEDULED)
    service = service_on(letter.deliver_on + timedelta(days=days_from_delivery))
    assert service.is_due(letter) is expected


def test_schedule_counts_term_from_today(make_letter):
    letter = make_letter()
    service_on(TODAY).schedule(letter, years=3)
    assert letter.status is Status.SCHEDULED
    assert letter.written_on == TODAY                  # Р1: дата написання — день планування
    assert letter.deliver_on == date(2033, 6, 15)



@pytest.mark.parametrize("years", [0, 26])    # обидві межі недопустимого терміну
def test_invalid_term_keeps_letter_draft(make_letter, years):
    letter = make_letter()
    with pytest.raises(ValueError, match="від 1 до 25 років"):
        service_on(TODAY).schedule(letter, years)
    assert letter.status is Status.DRAFT     # лист не «завис» у стані заплановано без дати
    assert letter.deliver_on is None

# --- таблиця рішень для deliver() (docs/test-design.md, розділ 4) ---

def test_due_letter_is_sent_and_marked(make_letter):           # стовпець 1
    letter = make_letter(status=Status.SCHEDULED)
    mail = Mock()
    sent = service_on(letter.deliver_on, mail).deliver(letter)
    assert sent is True
    mail.send.assert_called_once_with("future.me@example.com", 42)
    assert letter.status is Status.SENT


def test_mail_failure_leaves_letter_scheduled(make_letter):     # стовпець 2
    letter = make_letter(status=Status.SCHEDULED)
    mail = Mock()
    mail.send.side_effect = MailError("SMTP недоступний")
    sent = service_on(letter.deliver_on, mail).deliver(letter)
    assert sent is False
    mail.send.assert_called_once()
    assert letter.status is Status.SCHEDULED


def test_letter_before_delivery_day_is_not_sent(make_letter):   # стовпець 3
    letter = make_letter(status=Status.SCHEDULED)
    mail = Mock()
    sent = service_on(letter.deliver_on - timedelta(days=1), mail).deliver(letter)
    assert sent is False
    mail.send.assert_not_called()
    assert letter.status is Status.SCHEDULED


def test_sent_letter_is_not_sent_again(make_letter):            # стовпець 4
    letter = make_letter(status=Status.SENT)
    mail = Mock()
    assert service_on(letter.deliver_on, mail).deliver(letter) is False
    mail.send.assert_not_called()


def test_draft_is_never_sent(make_letter):                      # стовпець 5
    letter = make_letter()
    mail = Mock()
    assert service_on(TODAY, mail).deliver(letter) is False
    mail.send.assert_not_called()
    assert letter.status is Status.DRAFT
