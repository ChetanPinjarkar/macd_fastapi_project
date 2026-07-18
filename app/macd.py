import pandas as pd


def compute_macd(
    df: pd.DataFrame,
    price_col: str = "close_price",
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9,
) -> pd.DataFrame:
    """
    Computes MACD line, signal line, and histogram for a price series.

    df must be sorted ascending by timestamp and contain `price_col`.
    Returns the same df with three new columns: macd_line, signal_line, histogram.

    Formulas:
      MACD line     = EMA(fast_period) - EMA(slow_period)
      Signal line   = EMA(signal_period) of the MACD line
      Histogram     = MACD line - Signal line
    """
    if df.empty:
        return df

    df = df.sort_values("timestamp").reset_index(drop=True)

    ema_fast = df[price_col].ewm(span=fast_period, adjust=False).mean()
    ema_slow = df[price_col].ewm(span=slow_period, adjust=False).mean()

    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
    histogram = macd_line - signal_line

    df["macd_line"] = macd_line
    df["signal_line"] = signal_line
    df["histogram"] = histogram

    return df
