from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import TextIO

_REQUIRED_COLUMNS = {
    "SEM_EXM_EXCH_ID", "SEM_SEGMENT", "SEM_SMST_SECURITY_ID",
    "SEM_INSTRUMENT_NAME", "SEM_TRADING_SYMBOL",
}
_MAX_MASTER_BYTES = 100 * 1024 * 1024


@dataclass(frozen=True)
class DhanInstrument:
    exchange: str
    segment: str
    security_id: str
    instrument_type: str
    trading_symbol: str
    display_name: str
    expiry_date: str | None
    strike_price: Decimal | None
    option_type: str | None
    lot_size: int | None
    tick_size: Decimal | None


@dataclass(frozen=True)
class InstrumentMaster:
    sha256: str
    row_count: int
    instruments: tuple[DhanInstrument, ...]


def _optional_decimal(value: str | None) -> Decimal | None:
    if value is None or not value.strip():
        return None
    try:
        number = Decimal(value.strip())
    except InvalidOperation as exc:
        raise ValueError("Instrument master contains an invalid decimal field") from exc
    if not number.is_finite():
        raise ValueError("Instrument master contains a non-finite decimal field")
    return number


def parse_dhan_instrument_master(content: bytes) -> InstrumentMaster:
    """Parse an owner-supplied official Dhan CSV; never downloads or trusts arbitrary URLs."""
    if not content or len(content) > _MAX_MASTER_BYTES:
        raise ValueError("Instrument master file is empty or exceeds 100 MB")
    digest = hashlib.sha256(content).hexdigest()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Instrument master must be UTF-8 CSV") from exc

    reader = csv.DictReader(io.StringIO(text))
    columns = set(reader.fieldnames or [])
    if not _REQUIRED_COLUMNS.issubset(columns):
        raise ValueError("Instrument master is missing required Dhan columns")

    instruments: list[DhanInstrument] = []
    seen: set[tuple[str, str, str]] = set()
    for row in reader:
        security_id = (row.get("SEM_SMST_SECURITY_ID") or "").strip()
        exchange = (row.get("SEM_EXM_EXCH_ID") or "").strip()
        segment = (row.get("SEM_SEGMENT") or "").strip()
        symbol = (row.get("SEM_TRADING_SYMBOL") or "").strip()
        instrument_type = (row.get("SEM_INSTRUMENT_NAME") or "").strip()
        if not security_id.isdigit() or not exchange or not segment or not symbol:
            raise ValueError("Instrument master contains an invalid required row")
        identity = (exchange, segment, security_id)
        if identity in seen:
            raise ValueError("Instrument master contains duplicate security identity")
        seen.add(identity)
        lot_text = (row.get("SEM_LOT_UNITS") or "").strip()
        lot_size = int(lot_text) if lot_text else None
        if lot_size is not None and lot_size <= 0:
            raise ValueError("Instrument master contains invalid lot size")
        tick = _optional_decimal(row.get("SEM_TICK_SIZE"))
        strike = _optional_decimal(row.get("SEM_STRIKE_PRICE"))
        instruments.append(DhanInstrument(
            exchange=exchange,
            segment=segment,
            security_id=security_id,
            instrument_type=instrument_type,
            trading_symbol=symbol,
            display_name=(row.get("SEM_CUSTOM_SYMBOL") or symbol).strip(),
            expiry_date=(row.get("SEM_EXPIRY_CODE") or "").strip() or None,
            strike_price=strike,
            option_type=(row.get("SEM_OPTION_TYPE") or "").strip() or None,
            lot_size=lot_size,
            tick_size=tick,
        ))
    if not instruments:
        raise ValueError("Instrument master contains no instruments")
    return InstrumentMaster(digest, len(instruments), tuple(instruments))
