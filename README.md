# MACD FastAPI Service (AWS RDS backed)

A FastAPI service that stores stock/crypto price history in an **AWS RDS
(PostgreSQL)** database and computes the **MACD** (Moving Average
Convergence Divergence) indicator on demand or on a saved schedule.

## Project structure
```
macd_fastapi_project/
├── app/
│   ├── __init__.py
│   ├── database.py     # SQLAlchemy engine/session, reads RDS creds from .env
│   ├── models.py        # price_data and macd_results tables
│   ├── schemas.py        # Pydantic request/response models
│   ├── macd.py           # Pure MACD calculation (pandas EWM)
│   └── main.py           # FastAPI app + endpoints
├── requirements.txt
├── .env.example
└── README.md
```

## 1. Set up AWS RDS
1. In the AWS Console, create an RDS PostgreSQL instance (free tier works for testing).
2. Note the **endpoint**, **port** (default 5432), **DB name**, **master username**, and **password**.
3. Make sure the RDS security group allows inbound connections from your machine/server (port 5432).

## 2. Configure environment
```bash
cp .env.example .env
# then edit .env with your real RDS endpoint/credentials
```

## 3. Install dependencies
```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 4. Run the API
```bash
uvicorn app.main:app --reload
```
Tables (`price_data`, `macd_results`) are auto-created in RDS on startup.
Visit **http://127.0.0.1:8000/docs** for interactive Swagger UI.

## API Endpoints

| Method | Path                    | Purpose                                             |
|--------|--------------------------|------------------------------------------------------|
| GET    | `/health`                | Verify API + RDS connectivity                        |
| POST   | `/prices/`               | Bulk-insert OHLC close prices for a symbol            |
| GET    | `/prices/{symbol}`       | Fetch stored price history                            |
| GET    | `/macd/{symbol}`         | Compute MACD on the fly (not saved)                   |
| POST   | `/macd/{symbol}/save`    | Compute MACD and persist it to `macd_results`         |
| GET    | `/macd/{symbol}/history` | Fetch previously saved MACD results                   |

### Example: load prices
```bash
curl -X POST http://127.0.0.1:8000/prices/ \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "AAPL",
    "prices": [
      {"timestamp": "2026-06-01T00:00:00", "close_price": 190.2},
      {"timestamp": "2026-06-02T00:00:00", "close_price": 191.5},
      {"timestamp": "2026-06-03T00:00:00", "close_price": 189.8}
    ]
  }'
```

### Example: compute MACD (default 12/26/9)
```bash
curl http://127.0.0.1:8000/macd/AAPL
```

### Example: compute and persist MACD with custom periods
```bash
curl -X POST http://127.0.0.1:8000/macd/AAPL/save \
  -H "Content-Type: application/json" \
  -d '{"fast_period": 12, "slow_period": 26, "signal_period": 9}'
```

## Notes
- Needs at least `slow_period` (default 26) price points before MACD can be computed.
- Uses `ON CONFLICT` upserts so re-loading prices or re-saving MACD for the same symbol/timestamp won't create duplicates.
- Swap `postgresql+psycopg2` for `mysql+pymysql` in `database.py` if your RDS instance runs MySQL/MariaDB instead of PostgreSQL (and adjust `pg_insert` to the MySQL equivalent `insert().on_duplicate_key_update`).
- For production: use Alembic migrations instead of `Base.metadata.create_all`, and store secrets in AWS Secrets Manager / Parameter Store rather than a plain `.env` file.
