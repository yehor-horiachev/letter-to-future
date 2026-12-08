from datetime import date


class FakeClock:
    """Заглушка годинника (stub): «сьогодні» задає тест, а не системний час."""

    def __init__(self, today: date):
        self._today = today

    def today(self) -> date:
        return self._today
