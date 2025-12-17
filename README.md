# 🚀 Google Search SEO Tool với AI Analysis

Tool tìm kiếm Google, phân tích SEO bằng DeepSeek AI, lưu vào PostgreSQL và hiển thị trên Dashboard.

## 🏗️ KIẾN TRÚC HỆ THỐNG

```
┌─────────────────────┐
│  google_search_tool │  ← Command Line (Python)
│  (Selenium Chrome)  │
└──────────┬──────────┘
           │ 1. Search Google
           │ 2. DeepSeek Analysis
           ↓
┌─────────────────────┐
│    FastAPI Server   │  ← Backend API (Python)
│    (Port 8000)      │
└──────────┬──────────┘
           │ Save to DB
           ↓
┌─────────────────────┐
│   PostgreSQL DB     │  ← Database (Port 5455)
│  (Docker Container) │
└──────────┬──────────┘
           │ Query data
           ↓
┌─────────────────────┐
│  Next.js Dashboard  │  ← Frontend (Port 3002)
│    (React/TS)       │
└─────────────────────┘
```

---

## 📋 MỤC LỤC
- [Cài đặt](#cài-đặt)
- [Khởi động hệ thống](#khởi-động-hệ-thống)
- [Sử dụng Tool](#sử-dụng-tool)
- [API Endpoints](#api-endpoints)
- [Dashboard](#dashboard)
- [Query Database](#query-database)
- [Quản lý Docker](#quản-lý-docker)
- [Giới hạn kỹ thuật](#giới-hạn-kỹ-thuật)

---

## 🔧 CÀI ĐẶT

### 1. Clone và setup
```bash
cd /Users/admin/HieuTo/Base/Seolink
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Khởi động database
```bash
docker-compose up -d
```

### 3. Kiểm tra database
```bash
docker exec seo_analysis_db psql -U seouser -d seo_analysis -c "\dt"
```

---

## 🚀 KHỞI ĐỘNG HỆ THỐNG

### ✅ Khởi động tất cả services

**Terminal 1: Database**
```bash
docker-compose up -d
```

**Terminal 2: FastAPI Backend**
```bash
source .venv/bin/activate
python api_server.py
```
→ API: http://localhost:8000
→ Swagger UI: http://localhost:8000/docs

**Terminal 3: Next.js Dashboard**
```bash
cd seo-dashboard
npm run dev
```
→ Dashboard: http://localhost:3002

---

## 🔍 SỬ DỤNG TOOL

### 🔍 Tìm kiếm Google

#### Mode 1: Interactive (khuyên dùng)
```bash
source .venv/bin/activate
python google_search_tool.py
```

Nhập:
- Keyword: `thiết kế website`
- Số lượng: `5` (hoặc Enter để dùng mặc định)

#### Mode 2: Command-line arguments
```bash
source .venv/bin/activate
python google_search_tool.py "gạch ngói cao cấp" 5
```

**Workflow tự động:**
```
1. 🔍 Google Search (Selenium)
   → Gõ từng ký tự như người thật
   → Chụp screenshot gợi ý
   → Lấy top N results (organic)

2. 🤖 DeepSeek AI Analysis
   → Phân tích 50+ yếu tố SEO
   → Tạo báo cáo markdown

3. 📡 Gửi tới FastAPI
   → Parse markdown
   → Lưu vào PostgreSQL
   → Auto-delete markdown files

4. 📊 Xem trên Dashboard
   → http://localhost:3002
```

---

## 📡 API ENDPOINTS

FastAPI server cung cấp các endpoints sau:

### Health Check
```bash
GET http://localhost:8000/health
```

### Submit Analysis (từ tool)
```bash
POST http://localhost:8000/api/analysis/submit
Content-Type: application/json

{
  "keyword": "thiết kế web",
  "url": "https://example.com",
  "rank": 1,
  "markdown_path": "analysis_reports/analysis_example_123.md"
}
```

### Get Keywords
```bash
GET http://localhost:8000/api/keywords
```

Response:
```json
{
  "success": true,
  "data": [
    {
      "keyword": "thiết kế web",
      "total_urls": 5,
      "avg_score": 7.2,
      "last_analysis": "2025-11-21T10:00:00"
    }
  ]
}
```

### Get Analysis
```bash
# Tất cả
GET http://localhost:8000/api/analysis

# Filter by keyword
GET http://localhost:8000/api/analysis?keyword=thiết%20kế%20web&limit=50
```

### Get Detail
```bash
GET http://localhost:8000/api/analysis/{id}
```

### Delete Analysis
```bash
DELETE http://localhost:8000/api/analysis/{id}
```

### Stats
```bash
GET http://localhost:8000/api/stats
```

---

## 📊 DASHBOARD

Dashboard Next.js tại **http://localhost:3002**

**Tính năng:**
- 📋 Xem danh sách keywords
- 📈 So sánh SEO score giữa các URLs
- 📊 Chi tiết 50+ metrics cho mỗi URL
- 💪 Strengths, Weaknesses, Opportunities
- 🔍 Related searches (People Also Search)
- 🎯 Filter theo keyword
- 📱 Responsive design

**Tech Stack:**
- Next.js 14 (App Router)
- TypeScript
- Tailwind CSS
- Lucide Icons

---

## 🗄️ QUERY DATABASE

---

## 🗄️ QUERY DATABASE

### 📊 Query nhanh
```bash
source .venv/bin/activate
python query_db.py
```

Hiển thị:
- Tổng số báo cáo
- Top websites theo SEO score
- So sánh Title, Content, Heading
- Weaknesses phổ biến

### 🖥️ Interactive CLI
```bash
source .venv/bin/activate
python db_cli.py
```

Menu:
```
1. Summary thống kê
2. List tất cả records
3. Search by keyword
4. Compare URLs
5. Export to CSV
6. Exit
```

### 🐘 PostgreSQL CLI
```bash
docker exec -it seo_analysis_db psql -U seouser -d seo_analysis
```

Queries:
```sql
-- Xem tất cả records
SELECT id, keyword, url, overall_score FROM seo_on_page;

-- Tìm theo keyword
SELECT * FROM seo_on_page WHERE keyword = 'thiết kế website';

-- Top 5 theo score
SELECT url, overall_score FROM seo_on_page ORDER BY overall_score DESC LIMIT 5;
```

---

## 🐳 QUẢN LÝ DOCKER

### Start/Stop
```bash
# Start
docker-compose up -d

# Stop
docker-compose stop

# Restart
docker-compose restart

# Stop và xóa containers (giữ data)
docker-compose down

# Stop và xóa tất cả (MẤT DATA!)
docker-compose down -v
```

### Logs
```bash
docker-compose logs -f postgres
docker-compose logs -f pgadmin
```

### Xóa dữ liệu
```bash
docker exec seo_analysis_db psql -U seouser -d seo_analysis -c "
TRUNCATE TABLE contents CASCADE;
TRUNCATE TABLE seo_on_page CASCADE;
"
```

### Backup/Restore
```bash
# Backup
docker exec seo_analysis_db pg_dump -U seouser seo_analysis > backup.sql

# Restore
docker exec -i seo_analysis_db psql -U seouser -d seo_analysis < backup.sql
```

---

## 📁 CẤU TRÚC DỰ ÁN

```
Seolink/
├── app/                        # FastAPI Backend (Clean Architecture)
│   ├── main.py                 # FastAPI application entry
│   ├── models/
│   │   └── database.py         # Database connection (Singleton)
│   ├── schemas/
│   │   └── analysis.py         # Pydantic schemas
│   ├── repositories/
│   │   └── analysis_repository.py  # Data access layer
│   ├── services/
│   │   └── analysis_service.py     # Business logic
│   └── routes/
│       └── analysis.py         # API endpoints
│
├── seo-dashboard/              # Next.js Frontend
│   ├── app/
│   │   ├── page.tsx            # Home page
│   │   └── detail/[id]/page.tsx # Detail page
│   └── .env.local              # API URL config
│
├── google_search_tool.py       # Google search + crawl + auto analysis
├── comprehensive_analyzer.py   # DeepSeek AI analysis engine
├── save_to_db.py              # Parse Markdown → PostgreSQL
├── query_db.py                # Query database CLI
├── db_cli.py                  # Interactive database CLI
│
├── docker-compose.yml         # Docker setup
├── database_simple_schema.sql # Database schema
├── requirements.txt           # Python dependencies
├── README.md                  # Documentation
│
├── results/                   # CSV files + screenshots
├── analysis_reports/          # Markdown reports (auto-deleted)
└── .venv/                     # Virtual environment
```

---

## 🔐 CREDENTIALS

### PostgreSQL
```
Host: localhost
Port: 5455
Database: seo_analysis
Username: seouser
Password: seopass123
```

### pgAdmin (Web UI)
```
URL: http://localhost:5050
Email: admin@seoanalysis.com
Password: admin123
```

### DeepSeek API
```
API Key: sk-83b5d37f93e14e758a32b71aebbc46aa
Base URL: https://api.deepseek.com
Model: deepseek-chat
```

---

## 🎯 WORKFLOW

```bash
# 1. Start database
docker-compose up -d

# 2. Activate venv
source .venv/bin/activate

# 3. Run search tool
python google_search_tool.py "gạch ngói" 5
# Hoặc: python google_search_tool.py (interactive mode)

# 4. Query database
python query_db.py
# Hoặc: python db_cli.py (interactive)
```

---

## 🌟 TÍNH NĂNG

✅ **Google Search**
- Gõ từng ký tự như người dùng thật
- Chụp 1 screenshot gợi ý sau khi gõ xong
- Phân biệt Ads vs Organic results
- Chụp screenshot top + bottom của SERP

✅ **AI Analysis (DeepSeek)**
- Phân tích chi tiết 50+ yếu tố SEO
- Scoring: Title, Meta, Heading, Content, UX, Technical
- Báo cáo tiếng Việt chuyên nghiệp
- Gợi ý cải thiện cụ thể

✅ **Database (PostgreSQL)**
- 2 tables: seo_on_page + contents
- Auto-delete markdown files sau khi save
- Query tools: CLI, Interactive, SQL

---

## 📚 EXAMPLES

### Example 1: Command-line search
```bash
# Interactive mode
python google_search_tool.py

# CLI arguments
python google_search_tool.py "gạch ngói cao cấp" 5
```

### Example 2: Query database
```python
import psycopg2

conn = psycopg2.connect(
    host='localhost',
    port=5455,
    database='seo_analysis',
    user='seouser',
    password='seopass123'
)

cur = conn.cursor()
cur.execute("SELECT keyword, url, overall_score FROM seo_on_page ORDER BY overall_score DESC LIMIT 5")

for row in cur.fetchall():
    print(f"{row[0]} | {row[1]} | Score: {row[2]}/10")

conn.close()
```

---

## ⚡ QUICK TIPS

### Aliases (thêm vào ~/.bashrc hoặc ~/.zshrc)
```bash
alias seo-search='cd /Users/admin/HieuTo/Base/Seolink && source .venv/bin/activate && python google_search_tool.py'
alias seo-query='cd /Users/admin/HieuTo/Base/Seolink && source .venv/bin/activate && python query_db.py'
alias seo-cli='cd /Users/admin/HieuTo/Base/Seolink && source .venv/bin/activate && python db_cli.py'
alias seo-db='docker exec -it seo_analysis_db psql -U seouser -d seo_analysis'
```

Sau đó dùng:
```bash
seo-search   # Command line search
seo-query    # Query database
seo-cli      # Interactive CLI
seo-db       # PostgreSQL CLI
```

---

## 🐛 TROUBLESHOOTING

### Port 5001 already in use
```bash
# Mac: Tắt AirPlay Receiver
# System Preferences → General → AirDrop & Handoff → AirPlay Receiver: OFF

# Hoặc kill process
lsof -ti:5001 | xargs kill -9
```

### ChromeDriver error
```bash
# Xóa cache
rm -rf ~/.wdm/drivers/chromedriver

# Tool sẽ tự download lại khi chạy
```

### Database connection refused
```bash
# Check Docker
docker ps | grep seo_analysis_db

# Restart
docker-compose restart

# Check logs
docker-compose logs postgres
```

---

---

## ⚠️ GIỚI HẠN KỸ THUẬT

### Selenium ChromeDriver và GUI Access

Tool này sử dụng Selenium với ChromeDriver để tự động hóa Google Search. ChromeDriver **yêu cầu full TTY/GUI access** để khởi tạo browser.

**Không hoạt động:**
- ❌ API Server (subprocess) - ChromeDriver treo khi khởi tạo
- ❌ Background workers/threads - Không có GUI access
- ❌ Queue systems - ChromeDriver không thể mở browser

**Hoạt động:**
- ✅ Command-line trực tiếp - Full terminal access
- ✅ Interactive mode - Full GUI access

**Lý do kỹ thuật:**
Khi chạy từ subprocess hoặc background task:
1. ChromeDriver.install() cần GUI để download driver
2. webdriver.Chrome() cần display để tạo browser instance
3. Chrome process khởi tạo nhưng treo khi thiếu X11/display

**Giải pháp:**
Chỉ chạy tool từ terminal với interactive session:
```bash
source .venv/bin/activate
python google_search_tool.py "keyword" 5
```

---

## 📞 SUPPORT

- **Source**: `/Users/admin/HieuTo/Base/Seolink`

---

🚀 **HỆ THỐNG SẴN SÀNG - CHỈ DÙNG COMMAND LINE!**
