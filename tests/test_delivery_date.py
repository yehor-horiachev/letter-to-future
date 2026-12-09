from datetime import date

import pytest

from letter.delivery import delivery_date

WRITTEN = date(2026, 12, 9)


@pytest.mark.parametrize(
    "years, expected",
    [
        (1, date(2027, 12, 9)),    # межа: мінімальний термін
        (10, date(2036, 12, 9)),   # типове значення класу «допустимий»
        (25, date(2051, 12, 9)),   # межа: максимальний термін
    ],
    ids=["1-рік-мінімум", "10-років", "25-років-максимум"],
)
def test_allowed_term_moves_date_by_whole_years(years, expected):
    assert delivery_date(WRITTEN, years) == expected


@pytest.mark.parametrize(
    "years",
    [
        0,     # межа: перше недопустиме значення знизу
        -1,    # клас «замалий»: від'ємний термін
        26,    # межа: перше недопустиме значення згори
    ],
)
def test_term_outside_1_to_25_years_is_rejected(years):
    # повний збіг: це повідомлення побачить користувач API у відповіді 400
    with pytest.raises(ValueError, match=rf"^Термін доставки має бути від 1 до 25 років, отримано {years}$"):
        delivery_date(WRITTEN, years)


@pytest.mark.parametrize(
    "years",
    [
        1.5,     # дробовий термін
        "5",     # рядок з форми, не перетворений на число
        True,    # Р2: bool у Python — підклас int, але «True років» не має сенсу
    ],
)
def test_term_must_be_whole_number_of_years(years):
    # ЛР4: підрядок пропускав мутантів «XX…XX» і малу літеру — перевіряємо весь текст
    with pytest.raises(ValueError, match=r"^Термін доставки має бути цілою кількістю років$"):
        delivery_date(WRITTEN, years)


@pytest.mark.parametrize(
    "written_on, years, expected",
    [
        (date(2028, 2, 28), 1, date(2029, 2, 28)),    # сусід межі: 28 лютого не зсувається
        (date(2028, 2, 29), 1, date(2029, 2, 28)),    # правило варіанта: 29.02 → 28.02 у невисокосний рік
        (date(2028, 2, 29), 4, date(2032, 2, 29)),    # Р3: у високосний рік 29 лютого лишається
        (date(2080, 2, 29), 20, date(2100, 2, 28)),   # Р3: 2100 не високосний (вікове правило)
        (date(2028, 3, 1), 1, date(2029, 3, 1)),      # сусід межі з іншого боку
        (date(2026, 12, 31), 25, date(2051, 12, 31)), # кінець року і максимальний термін
    ],
    ids=["28-лютого", "29-лютого-у-невисокосний", "29-лютого-у-високосний", "29-лютого-у-2100",
         "1-березня", "31-грудня"],
)
def test_calendar_edge_cases(written_on, years, expected):
    assert delivery_date(written_on, years) == expected
