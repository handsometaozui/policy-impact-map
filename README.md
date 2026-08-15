# PolicyGraph — 政策影响图谱

> 一份政策，一张图看清 A 股传导链

输入一段中文政策文本（或从政策库选择），自动生成**政策 → 产业环节 → A 股上市公司**三层影响传导图谱，并输出结构化研判报告与 Word 文档。

---

## 核心功能

| 功能 | 说明 |
|------|------|
| 📄 政策库 | 自动爬取国务院 / 发改委 / 生态环境部最新政策（每 6 小时），支持搜索、来源筛选、领域标签、手动抓取、粘贴任意文本 |
| 🕸️ 影响图谱生成 | 五阶段流水线推理，输出带方向（利好/利空/中性）、强度、机制说明的三层有向图 |
| 🛡️ 防幻觉设计 | 影响链推理受公司库真实行业词表约束；企业遴选只能从数据库候选池（全库 5,862 家 A 股）中选取，杜绝编造股票 |
| 🔁 人机协同 refine | 移除不认可的公司、搜索添加遗漏公司，一键"基于调整重新推理"，图谱与报告同步更新 |
| 📊 分析报告 | Markdown 研判报告：政策要点、分环节影响、个股清单，支持一键导出 `.docx` |
| ⚡ 实时流式分析 | SSE 流式进度推送，五阶段全链路可见 |

---

## 技术架构

```
┌──────────────────────────────────────────────────────┐
│                前端 (React + AntV G6)                  │
│  政策库  →  分析进度页 (SSE)  →  结果页                │
│     图谱视图（A 股红涨绿跌）/ 报告视图 / 要点 JSON      │
│     refine：删/加企业 → 重新推理                       │
└────────────────────┬─────────────────────────────────┘
                     │ HTTP / SSE（nginx 反向代理）
┌────────────────────▼─────────────────────────────────┐
│                  后端 (FastAPI)                        │
│                                                        │
│  要素抽取 ─► 影响链推理 ─► 候选匹配 ─► 企业遴选 ─► 报告 │
│  (LLM)      (LLM+行业词表)  (SQLite)   (LLM+候选池)     │
│                                                        │
│  SQLite：政策库 / A 股公司库(AKShare) / 分析缓存        │
│  爬虫 sources：gov.cn / 发改委 / 生态环境部             │
└──────────────────────────────────────────────────────┘
          LLM: DeepSeek API (deepseek-chat)
```

**前端**：React 18 · TypeScript · Vite · AntV G6 v5 · react-router  
**后端**：FastAPI · Pydantic v2 · aiosqlite · python-docx · APScheduler  
**LLM**：DeepSeek Chat API（受约束推理）  
**部署**：Docker Compose（nginx 静态托管 + API 反向代理）

---

## Docker 一键部署（推荐）

```bash
# 1. 配置 API Key
cp backend/.env.example backend/.env
#    编辑 backend/.env，填写 DEEPSEEK_API_KEY

# 2. 构建并启动（后端 :8000，前端 :80）
docker compose -f docker-compose.demo.yml up --build -d

# 3. 冒烟测试（9 项检查应全部通过）
python smoke.py http://localhost:8000 http://localhost
```

浏览器访问：**http://localhost**

镜像内置 4 条已分析的预制政策（新能源汽车购置税减免 / 动力电池规范条件 / 全国统一大市场 / 锂电产业链），打开即有可演示图谱；点击任意"点击分析"状态的政策可现场运行完整流水线。

---

## 本地开发

### 前置条件

- Python 3.11+ · Node.js 20+ · [DeepSeek API Key](https://platform.deepseek.com/)

### 启动

```bash
# 后端
cd backend
pip install -e ".[dev]"
cp .env.example .env        # 填写 DEEPSEEK_API_KEY
uvicorn app.main:app --port 8000

# 前端
cd frontend
npm ci
npm run dev                  # http://localhost:5173
```

### 测试

```bash
cd backend && pytest         # 后端 56 项单测 + 集成测试
cd frontend && npm run build # 前端类型检查 + 构建
```

---

## 项目结构

```
Policy_Impact_Map/
├── backend/
│   ├── app/
│   │   ├── api/          # analyze / policies / companies / export 路由
│   │   ├── core/         # 核心流水线
│   │   │   ├── pipeline.py           # 五阶段编排
│   │   │   ├── policy_parser.py      # LLM 要素抽取
│   │   │   ├── chain_reasoner.py     # LLM 影响链推理（行业词表约束）
│   │   │   ├── company_selector.py   # 候选检索 + LLM 企业遴选（防幻觉）
│   │   │   ├── report_builder.py     # 报告生成
│   │   │   └── sources/              # 政策爬虫（gov.cn / 发改委 / 生态环境部）
│   │   ├── models/       # Pydantic 数据模型
│   │   ├── infra/        # LLM Client / SQLite 访问层
│   │   ├── export/       # docx 导出
│   │   └── prompts/      # LLM Prompt 模板
│   ├── scripts/
│   │   ├── seed_db.py           # 预制政策入库
│   │   └── sync_companies.py    # A 股公司库全量同步（AKShare）
│   └── tests/
├── frontend/
│   └── src/
│       ├── pages/        # 政策库 / 分析进度 / 结果 / 分析历史 / 数据概览
│       ├── components/   # GraphCanvas / DetailPanel / CompanySearch / PasteModal
│       ├── api/          # API client (fetch + SSE)
│       └── types/        # TypeScript 类型定义
├── docker-compose.demo.yml     # 演示用（生产级）
├── smoke.py                    # 冒烟测试
└── DEMO.md                     # Demo Day 操作手册
```

---

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/health` | 健康检查 |
| `GET` | `/api/policies` | 政策列表（搜索/筛选/分页） |
| `GET` | `/api/policies/{id}` | 获取分析结果 |
| `POST` | `/api/analyze` | 提交政策文本或 policy_id，返回 `task_id` |
| `GET` | `/api/analyze/{task_id}/stream` | SSE 流式进度 |
| `POST` | `/api/analyze/{task_id}/refine` | 基于删/加企业调整重新推理 |
| `GET` | `/api/companies/search` | A 股公司搜索（refine 添加用） |
| `GET` | `/api/stats` | 数据概览统计 |
| `POST` | `/api/export/{id}/docx` | 导出 Word 文档 |
| `POST` | `/api/crawl` | 手动触发政策抓取 |

---

## 冒烟测试

```bash
# 部署后执行（Docker 演示栈）
python smoke.py http://localhost:8000 http://localhost

# 本地开发环境
python smoke.py
```

---

## 许可与项目说明

本项目以 **MIT** 协议开源，详见 [LICENSE](LICENSE)。

本项目由同一团队自 2026 年 4 月起自主开发，代码、测试与性能压测数据均在本仓库中可查。
系统输出为政策传导机制的研判假设，**不构成投资建议**；不接入盘中行情，不生成买卖点或收益预测。
政策原文来自 gov.cn 等公开渠道，公司数据来自公开行情接口，不涉及个人信息。
