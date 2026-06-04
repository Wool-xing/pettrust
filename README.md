# PetTrust - Pet Healthcare Transparency / PetTrust 宠物医疗透明化平台

Pet healthcare price comparison and transparency. Search prices, compare hospitals, resolve disputes with AI, and manage pet profiles.

宠物医疗价格透明化平台。价格搜索、多院比价、AI争议鉴定、宠物档案管理。

## Features / 功能

- Price search across hospitals
- Hospital comparison & ranking
- AI dispute assessment
- Pet health timeline
- Vaccination schedule
- Insurance plan comparison (5 plans)
- Treatment cost estimator (12 procedures)
- Hospital reputation scoring
- Pet wellness score

- 跨医院价格搜索
- 医院比价与排名
- AI争议鉴定
- 宠物健康时间线
- 疫苗接种计划
- 保险方案对比（5种方案）
- 治疗费用估算（12项医疗项目）
- 医院声誉评分
- 宠物健康评分

## Tech Stack

- **Backend:** Python FastAPI + SQLAlchemy 2.0 (async) + PostgreSQL
- **Frontend:** React 19 + TypeScript + TailwindCSS + Vite + PWA
- **Auth:** JWT (HS256) + bcrypt + refresh token rotation
- **Rate Limiting:** slowapi (60 req/min global, 10/min auth)
- **AI:** DashScope (qwen-plus) - configurable via DASHSCOPE_MODEL env

## Quick Start

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env  # edit with your settings
uvicorn app.main:app --port 8002 --reload
```

API docs: http://localhost:8002/docs (development mode)

```bash
cd web
npm install
npm run dev
```

## Production

```bash
docker compose -f docker-compose.prod.yml up -d
# PostgreSQL + Redis + Nginx with SSL
```

Set all SECRET_KEY and DATABASE_URL env vars before starting.

## Tests

```bash
cd backend
python -m pytest tests/ -v
```

## License

MIT
