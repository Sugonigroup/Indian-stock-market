from decimal import Decimal

import pytest

from app.brokers.dhan.instruments import parse_dhan_instrument_master

HEADER = (
    "SEM_EXM_EXCH_ID,SEM_SEGMENT,SEM_SMST_SECURITY_ID,SEM_INSTRUMENT_NAME,"
    "SEM_TRADING_SYMBOL,SEM_CUSTOM_SYMBOL,SEM_LOT_UNITS,SEM_TICK_SIZE,"
    "SEM_STRIKE_PRICE,SEM_OPTION_TYPE,SEM_EXPIRY_CODE\n"
)


def test_parses_synthetic_instrument_master_and_hashes_source():
    csv_data = HEADER + "NSE,E,11536,EQUITY,TCS,TCS,1,0.05,,,\n"
    master = parse_dhan_instrument_master(csv_data.encode())
    assert master.row_count == 1
    assert master.instruments[0].security_id == "11536"
    assert master.instruments[0].tick_size == Decimal("0.05")
    assert len(master.sha256) == 64


def test_rejects_duplicate_instrument_identity():
    row = "NSE,E,11536,EQUITY,TCS,TCS,1,0.05,,,\n"
    with pytest.raises(ValueError, match="duplicate"):
        parse_dhan_instrument_master((HEADER + row + row).encode())


def test_rejects_missing_required_columns():
    with pytest.raises(ValueError, match="missing required"):
        parse_dhan_instrument_master(b"symbol,id\nTCS,11536\n")
