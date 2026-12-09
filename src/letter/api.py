"""HTTP API сервісу «Лист у майбутнє»: дата доставки листа."""
import os
import time
from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt

from letter.delivery import delivery_date

app = FastAPI(title="Лист у майбутнє")

# Імітація повільного «журналу доставок» на віддаленому сховищі для експерименту
# з навантаженням (ЛР4, крок 9). За замовчуванням вимкнено.
AUDIT_DELAY_MS = int(os.environ.get("AUDIT_DELAY_MS", "0"))


def write_audit(event: str) -> None:
    if AUDIT_DELAY_MS:
        time.sleep(AUDIT_DELAY_MS / 1000)   # синхронний виклик повільної залежності


class DeliveryRequest(BaseModel):
    written_on: date
    # Схема відсікає форму (не ціле, bool, рядок, абсурдні числа) — 422.
    # Межі терміну 1..25 — бізнес-правило з delivery.py, його порушення — 400.
    years: StrictInt = Field(ge=0, le=100)


class DeliveryResponse(BaseModel):
    written_on: date
    years: int
    deliver_on: date


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/letters/delivery-date", response_model=DeliveryResponse)
def calculate_delivery_date(req: DeliveryRequest) -> DeliveryResponse:
    try:
        deliver_on = delivery_date(req.written_on, req.years)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err
    write_audit(f"delivery date calculated: {deliver_on}")
    return DeliveryResponse(written_on=req.written_on, years=req.years, deliver_on=deliver_on)
