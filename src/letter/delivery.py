"""Дата доставки листа і його життєвий цикл: чернетка → заплановано → надіслано."""
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Protocol

MIN_YEARS = 1    # найкоротший термін, років
MAX_YEARS = 25   # найдовший термін, років


def delivery_date(written_on: date, years: int) -> date:
    """День, коли лист, написаний written_on, треба доставити через years років."""
    if isinstance(years, bool) or not isinstance(years, int):
        raise ValueError("Термін доставки має бути цілою кількістю років")
    if years < MIN_YEARS or years > MAX_YEARS:
        raise ValueError(f"Термін доставки має бути від {MIN_YEARS} до {MAX_YEARS} років, отримано {years}")
    year = written_on.year + years
    try:
        return written_on.replace(year=year)
    except ValueError:
        # 29 лютого, а рік доставки не високосний — доставляємо 28 лютого
        return date(year, 2, 28)


class Status(Enum):
    DRAFT = "чернетка"
    SCHEDULED = "заплановано"
    SENT = "надіслано"


ALLOWED = {
    (Status.DRAFT, Status.SCHEDULED),
    (Status.SCHEDULED, Status.DRAFT),
    (Status.SCHEDULED, Status.SENT),
}


class TransitionError(ValueError):
    """Заборонений перехід між станами листа."""


@dataclass
class Letter:
    id: int
    recipient_email: str
    status: Status = Status.DRAFT
    written_on: date | None = None
    deliver_on: date | None = None

    def _move(self, new: Status) -> None:
        if (self.status, new) not in ALLOWED:
            raise TransitionError(f"Перехід «{self.status.value}» → «{new.value}» заборонено")
        self.status = new

    def schedule(self, written_on: date, years: int) -> None:
        deliver_on = delivery_date(written_on, years)   # спершу перевірка терміну, потім зміна стану
        self._move(Status.SCHEDULED)
        self.written_on, self.deliver_on = written_on, deliver_on

    def unschedule(self) -> None:
        self._move(Status.DRAFT)
        self.written_on = self.deliver_on = None

    def mark_sent(self) -> None:
        self._move(Status.SENT)


class MailError(Exception):
    """Поштовий сервіс не зміг відправити лист."""


class Clock(Protocol):
    def today(self) -> date: ...


class MailService(Protocol):
    def send(self, email: str, letter_id: int) -> None: ...


class DeliveryService:
    def __init__(self, clock: Clock, mail: MailService):
        self.clock = clock
        self.mail = mail

    def schedule(self, letter: Letter, years: int) -> None:
        letter.schedule(self.clock.today(), years)

    def is_due(self, letter: Letter) -> bool:
        return letter.status is Status.SCHEDULED and self.clock.today() >= letter.deliver_on

    def deliver(self, letter: Letter) -> bool:
        """Надсилає лист, якщо настав день; True — лише після успішної відправки."""
        if not self.is_due(letter):
            return False
        try:
            # пошті — лише адреса і id (посилання); вміст листа зашифрований і сюди не потрапляє
            self.mail.send(letter.recipient_email, letter.id)
        except MailError:
            return False    # лишається «заплановано», завтра планувальник спробує знову
        letter.mark_sent()
        return True
