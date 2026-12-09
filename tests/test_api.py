import pytest
from fastapi.testclient import TestClient

from letter import api
from letter.api import app

URL = "/letters/delivery-date"


@pytest.fixture
def client():
    return TestClient(app)


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_delivery_date_for_ten_years(client):
    resp = client.post(URL, json={"written_on": "2026-12-09", "years": 10})
    assert resp.status_code == 200
    assert resp.json() == {"written_on": "2026-12-09", "years": 10, "deliver_on": "2036-12-09"}


def test_leap_day_moves_to_28_february(client):
    resp = client.post(URL, json={"written_on": "2028-02-29", "years": 1})
    assert resp.status_code == 200
    assert resp.json()["deliver_on"] == "2029-02-28"


@pytest.mark.parametrize("years", [0, 26], ids=["0-років", "26-років"])
def test_term_outside_rule_is_bad_request(client, years):
    resp = client.post(URL, json={"written_on": "2026-12-09", "years": years})
    assert resp.status_code == 400
    assert resp.json() == {"detail": f"Термін доставки має бути від 1 до 25 років, отримано {years}"}
    assert "Traceback" not in resp.text


@pytest.mark.parametrize(
    "body",
    [
        {"written_on": "2026-12-09", "years": "5"},                         # рядок замість числа (StrictInt)
        {"written_on": "2026-12-09", "years": 1.5},                         # дробовий термін
        {"written_on": "2026-12-09", "years": True},                        # bool не є кількістю років
        {"written_on": "2026-12-09", "years": -1},                          # схема: ge=0
        {"written_on": "2026-12-09", "years": 10**30},                      # схема: le=100, без переповнень
        {"written_on": "2027-02-29", "years": 1},                           # неіснуюча дата
        {"years": 1},                                                       # немає written_on
        {"written_on": "'; DROP TABLE letters;--", "years": 1},             # ін'єкція замість дати
        {"written_on": "2026-12-09", "years": "1 OR 1=1"},                  # ін'єкція замість числа
    ],
    ids=["рядок", "дріб", "bool", "від-ємний", "величезне-число", "29-лютого-2027",
         "без-дати", "sql-у-даті", "sql-у-терміні"],
)
def test_invalid_input_is_rejected_by_validation(client, body):
    resp = client.post(URL, json=body)
    assert resp.status_code == 422
    assert "Traceback" not in resp.text


def test_malformed_json_is_rejected_without_traceback(client):
    resp = client.post(URL, content=b'{"written_on": "2026-12-09", "years": ',
                       headers={"Content-Type": "application/json"})
    assert resp.status_code == 422
    assert "Traceback" not in resp.text


def test_slow_audit_is_called_only_when_enabled(client, monkeypatch):
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(api.asyncio, "sleep", fake_sleep)
    client.post(URL, json={"written_on": "2026-12-09", "years": 1})
    assert sleeps == []                                   # за замовчуванням аудит вимкнено
    monkeypatch.setattr(api, "AUDIT_DELAY_MS", 50)
    client.post(URL, json={"written_on": "2026-12-09", "years": 1})
    assert sleeps == [0.05]                               # 50 мс → 0,05 с
