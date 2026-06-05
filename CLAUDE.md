# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

pettrust (宠物医疗透明化平台) — 宠物医疗价格搜索、多院比价、争议鉴定、宠物档案、保险对比。

## Commands

```bash
# Backend
cd backend && uvicorn app.main:app --reload --port 8002
cd backend && python -m pytest -v
cd backend && docker compose -p pettrust up -d

# Frontend
cd web && npm run dev        # proxies /api → localhost:8002
cd web && npm run build
cd web && npm run test       # vitest
```

## Architecture

```
backend/app/
├── main.py                # FastAPI (port 8002)
├── config.py              # PETTRUST_ prefix
├── api/
│   ├── auth.py            # /auth/register, /auth/login (seeds 10 hospitals)
│   ├── hospitals.py       # /hospitals/ search + CRUD
│   ├── prices.py          # /prices/ search + stats (min/median/max)
│   ├── pets.py            # /pets/ CRUD + medical history
│   ├── disputes.py        # /disputes/ submit + AI assessment
│   └── dashboard.py       # /dashboard/ summary
├── models/__init__.py     # 7 tables: User, PetHospital, PriceRecord, Pet, DisputeCase, InsuranceProduct, Claim
├── core/                  # database, security, middleware, limiter, logging, context, _shared_path
└── services/              # ai_client, dispute_ai, price_compare, advanced_pet_tools, pet_health_tracker
```

## Data Models

- **User**: id, phone, hashed_password
- **PetHospital**: name, city, district, lat, lng, rating_avg, review_count, verified
- **PriceRecord**: hospital_id FK, procedure_name, pet_species, price, source_type(ugc/official/crawl)
- **Pet**: owner_id FK, name, species(cat/dog), breed, gender, weight_kg, medical_history(JSON)
- **DisputeCase**: user_id FK, hospital_id FK, pet_id FK, description, ai_assessment, vet_review, status
- **InsuranceProduct**: provider, product_name, monthly_premium, annual_limit, waiting_period
- **Claim**: user_id FK, pet_id FK, insurance_id FK, claim_amount, documents(JSON), status

## Ports

API 8002, PG 5435, Redis 6382

## Differentiated Features

- **PriceComparison** (`web/src/components/PriceComparison.tsx`): multi-hospital side-by-side comparison table with lowest-price highlighting
- **Price search + stats**: min/median/max with hospital ranking
- **Dispute AI**: AI-powered dispute assessment

## Extension Points

- UGC prices: add `POST /prices/report` with user-submitted price data
- Insurance: add provider comparison API
- Crawler: add scheduled crawler for hospital price data
