import pandas as pd
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from . import models, schemas
from .database import engine, get_db
from .macd import compute_macd

# Creates tables in RDS if they don't already exist.
# For production, prefer Alembic migrations instead of this.
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="MACD Service",
    description="Stores price data in AWS RDS and computes MACD indicators.",
    version="1.0.0",
)


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Simple check that the API is up and the RDS connection works."""
    db.execute(select(1))
    return {"status": "ok"}


@app.post("/prices/", status_code=201)
def add_prices(payload: schemas.PriceBulkCreate, db: Session = Depends(get_db)):
    """Bulk-insert price data for a symbol. Duplicate (symbol, timestamp) rows are skipped."""
    if not payload.prices:
        raise HTTPException(status_code=400, detail="prices list is empty")

    rows = [
        {
            "symbol": payload.symbol,
            "timestamp": p.timestamp,
            "close_price": p.close_price,
        }
        for p in payload.prices
    ]

    stmt = pg_insert(models.PriceData).values(rows)
    stmt = stmt.on_conflict_do_nothing(constraint="uq_symbol_timestamp")
    result = db.execute(stmt)
    db.commit()

    return {"symbol": payload.symbol, "rows_submitted": len(rows), "rows_inserted": result.rowcount}


@app.get("/prices/{symbol}", response_model=list[schemas.PriceOut])
def get_prices(symbol: str, limit: int = 500, db: Session = Depends(get_db)):
    """Fetch stored price history for a symbol, most recent last."""
    stmt = (
        select(models.PriceData)
        .where(models.PriceData.symbol == symbol)
        .order_by(models.PriceData.timestamp.desc())
        .limit(limit)
    )
    rows = db.execute(stmt).scalars().all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"No price data found for {symbol}")
    return list(reversed(rows))


def _load_price_dataframe(symbol: str, db: Session) -> pd.DataFrame:
    stmt = (
        select(models.PriceData.timestamp, models.PriceData.close_price)
        .where(models.PriceData.symbol == symbol)
        .order_by(models.PriceData.timestamp.asc())
    )
    rows = db.execute(stmt).all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"No price data found for {symbol}")
    return pd.DataFrame(rows, columns=["timestamp", "close_price"])


@app.get("/macd/{symbol}")
def get_macd(
    symbol: str,
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9,
    db: Session = Depends(get_db),
):
    """
    Compute MACD on-the-fly from stored price data (not persisted).
    Good for quick lookups without writing to macd_results.
    """
    df = _load_price_dataframe(symbol, db)
    if len(df) < slow_period:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least {slow_period} price points, only have {len(df)}",
        )

    result_df = compute_macd(df, fast_period=fast_period, slow_period=slow_period, signal_period=signal_period)

    return {
        "symbol": symbol,
        "params": {"fast_period": fast_period, "slow_period": slow_period, "signal_period": signal_period},
        "data": result_df[["timestamp", "macd_line", "signal_line", "histogram"]].to_dict(orient="records"),
    }


@app.post("/macd/{symbol}/save", response_model=dict)
def save_macd(
    symbol: str,
    params: schemas.MACDParams = schemas.MACDParams(),
    db: Session = Depends(get_db),
):
    """Compute MACD and persist the results into macd_results in RDS."""
    df = _load_price_dataframe(symbol, db)
    if len(df) < params.slow_period:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least {params.slow_period} price points, only have {len(df)}",
        )

    result_df = compute_macd(
        df,
        fast_period=params.fast_period,
        slow_period=params.slow_period,
        signal_period=params.signal_period,
    )

    rows = [
        {
            "symbol": symbol,
            "timestamp": r.timestamp,
            "macd_line": float(r.macd_line),
            "signal_line": float(r.signal_line),
            "histogram": float(r.histogram),
        }
        for r in result_df.itertuples()
    ]

    stmt = pg_insert(models.MACDResult).values(rows)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_macd_symbol_timestamp",
        set_={
            "macd_line": stmt.excluded.macd_line,
            "signal_line": stmt.excluded.signal_line,
            "histogram": stmt.excluded.histogram,
        },
    )
    db.execute(stmt)
    db.commit()

    return {"symbol": symbol, "rows_saved": len(rows)}


@app.get("/macd/{symbol}/history", response_model=list[schemas.MACDOut])
def get_macd_history(symbol: str, limit: int = 500, db: Session = Depends(get_db)):
    """Fetch previously-saved MACD results for a symbol."""
    stmt = (
        select(models.MACDResult)
        .where(models.MACDResult.symbol == symbol)
        .order_by(models.MACDResult.timestamp.desc())
        .limit(limit)
    )
    rows = db.execute(stmt).scalars().all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"No saved MACD results for {symbol}")
    return list(reversed(rows))
