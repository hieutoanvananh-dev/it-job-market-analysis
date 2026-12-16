# 📊 Phân tích thị trường tuyển dụng IT Việt Nam

<p align="center">
  <strong>Vietnam IT Job Market Analytics</strong><br>
  Pipeline tuyển dụng công khai: thu thập → chuẩn hóa → lưu trữ → phân tích → trực quan hóa
</p>

<p align="center">Python 3.10+ · PostgreSQL · Streamlit · Metabase · scikit-learn</p>

---

## 📚 Mục lục

- [Giới thiệu](#giới-thiệu)
- [Tính năng và kiến trúc](#tính-năng-và-kiến-trúc)
- [Cài đặt và cấu hình](#cài-đặt-và-cấu-hình)
- [Hướng dẫn chạy](#hướng-dẫn-chạy)
- [Mô hình dữ liệu và ETL](#mô-hình-dữ-liệu-và-etl)
- [Phân tích lương](#phân-tích-lương)
- [EDA và phân cụm](#eda-và-phân-cụm)
- [Dashboard và CV Matching](#dashboard-và-cv-matching)
- [Metabase BI](#metabase-bi)
- [Tự động hóa và triển khai](#tự-động-hóa-và-triển-khai)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Kiểm thử và xử lý sự cố](#kiểm-thử-và-xử-lý-sự-cố)
- [Quyền riêng tư](#quyền-riêng-tư)
- [Nhóm thực hiện](#nhóm-thực-hiện)

## Giới thiệu

Dự án thu thập tin tuyển dụng IT công khai từ **ITviec**, **TopDev** và **TopCV**, chuẩn hóa dữ liệu về một cấu trúc chung, rồi xuất CSV/JSON hoặc nạp vào PostgreSQL. Dữ liệu hỗ trợ phân tích kỹ năng, vị trí, địa điểm, lương, xu hướng tuyển dụng và mức độ phù hợp giữa CV với tin việc làm.

~~~mermaid
flowchart LR
    A[ITviec · TopDev · TopCV] --> B[Crawler]
    B --> C[(Raw CSV / JSON)]
    C --> D[ETL · làm sạch và chuẩn hóa]
    D --> E[(Processed CSV / JSON)]
    D --> F[(PostgreSQL)]
    F --> G[Streamlit]
    F --> H[SQL Views / Metabase]
    F --> I[EDA / K-Means]
    J[Scheduler / GitHub Actions] -.-> B
    B -. cảnh báo lỗi .-> K[Telegram / Email]
~~~

Dashboard mô tả **mẫu tin đã thu thập**, không đại diện toàn bộ thị trường hoặc toàn bộ tin trên mỗi website. Các nguồn có thể được thu thập ở những thời điểm khác nhau.

## Tính năng và kiến trúc

| Thành phần | Chức năng |
| --- | --- |
| Crawler đa nguồn | Thu thập theo cấu hình, lưu snapshot và trạng thái website |
| Enrichment | Bổ sung yêu cầu, kỹ năng, ngoại ngữ, phúc lợi từ chi tiết đã lưu |
| ETL | Làm sạch văn bản, URL, kỹ năng, địa điểm, thời gian và mức lương |
| PostgreSQL | Lưu công ty, tin tuyển dụng, kỹ năng và liên kết giữa tin với kỹ năng |
| Phân tích | EDA, SQL Views, biểu đồ và phân cụm kỹ năng |
| Phân tích lương | Phân biệt mức lương công khai, ước tính và dữ liệu chưa đủ |
| CV Matching | So sánh hồ sơ với yêu cầu tuyển dụng, nêu điểm khớp và thiếu |
| Giao diện | Dashboard Streamlit và tùy chọn Metabase |
| Tự động hóa | Scheduler cục bộ hoặc GitHub Actions, cảnh báo qua Telegram/email |

Crawler kiểm tra robots.txt, dùng User-Agent và độ trễ được cấu hình. Khi nguồn chặn request, trạng thái được ghi nhận thay vì cố vượt cơ chế giới hạn.

## Cài đặt và cấu hình

### Yêu cầu

- Python **3.10 trở lên**
- PostgreSQL **14 trở lên** hoặc Docker Desktop
- Java Runtime hoặc Docker nếu chạy Metabase

### Tạo môi trường Python

Chạy tại thư mục gốc dự án.

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .
```

Nếu không kích hoạt được môi trường:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

Cài pytest để chạy kiểm thử: `pip install -e ".[dev]"`.

### Tạo tệp môi trường

Sao chép .env.example thành .env.

```powershell
Copy-Item .env.example .env
```

macOS/Linux dùng lệnh `cp .env.example .env`. Không commit .env có mật khẩu hoặc token thật.

| Biến | Công dụng | Ví dụ |
| --- | --- | --- |
| DATABASE_URL | Chuỗi kết nối PostgreSQL | postgresql://user:password@host:port/it_job_market |
| USD_VND_RATE | Tỷ giá giả định dùng chuẩn hóa lương | 25000 |
| POSTGRES_PASSWORD | Mật khẩu PostgreSQL trong Compose | Tự đặt |
| POSTGRES_BIN | Vị trí binaries PostgreSQL cho tiện ích Windows | Để trống nếu tự phát hiện |
| ALERT_CHANNEL | none, telegram, email hoặc both | none |
| TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID | Gửi cảnh báo Telegram | Khi chọn Telegram |
| SMTP_HOST, SMTP_PORT, SMTP_SECURITY | Cấu hình máy chủ email | Cổng mặc định 587 |
| SMTP_USERNAME, SMTP_PASSWORD, ALERT_FROM, ALERT_TO | Tài khoản và địa chỉ email | Khi chọn email |
| BI_READER_PASSWORD, METABASE_* | Tài khoản/khóa BI | Khi chạy Metabase |

USD_VND_RATE là giả định cấu hình, không phải tỷ giá trực tiếp.

### Chọn PostgreSQL

**Docker Compose:** đặt cùng mật khẩu trong POSTGRES_PASSWORD và DATABASE_URL:

```dotenv
POSTGRES_PASSWORD=your_local_password
DATABASE_URL=postgresql://data_ana:your_local_password@127.0.0.1:55432/it_job_market
```

Khởi động database:

```bash
docker compose up -d db
```

Compose tạo database it_job_market, user data_ana, cổng host 55432 và lưu dữ liệu trong volume postgres_data.

**PostgreSQL đã cài sẵn:** tạo database it_job_market rồi đặt URL phù hợp, ví dụ:

```dotenv
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/it_job_market
```

**Cluster riêng trên Windows:** cần PostgreSQL binaries có initdb.exe và pg_ctl.exe. Khi .env chưa có DATABASE_URL, chạy:

```bash
python -m data_ana.local_postgres init
python -m data_ana.local_postgres status
```

Tiện ích tạo cluster tại 127.0.0.1:55432 và lưu connection string trong .env. Quản lý bằng lệnh start/stop; đặt POSTGRES_BIN nếu binaries không tự tìm thấy. Không dùng chế độ này khi đã cấu hình DATABASE_URL cho database khác.

## Hướng dẫn chạy

### Chạy pipeline đầy đủ

```bash
python crawler.py
```

Pipeline điều phối crawl → ETL → nạp database.

| Lệnh | Tác dụng |
| --- | --- |
| python crawler.py --max-pages 1 | Giới hạn trang để kiểm tra |
| python crawler.py --sources itviec topdev | Chọn nguồn crawl |
| python crawler.py --max-jobs 50 | Giới hạn tin trên mỗi nguồn |
| python crawler.py --skip-crawl | Dùng dữ liệu raw hiện có, tiếp tục ETL |
| python crawler.py --skip-db | Không nạp PostgreSQL |
| python crawler.py --config config/sites.example.json | Chỉ định cấu hình crawl |
| python crawler.py --raw data/raw/jobs.csv | Chọn CSV đầu vào/đầu ra |
| python crawler.py --out-dir data/processed | Chọn thư mục ETL |

Nên bắt đầu với giới hạn trang khi thử cấu hình để giảm số request.

### Chạy crawler độc lập

Mặc định crawler đọc config/sites.example.json và xuất data/raw/jobs.csv.

```bash
python -m data_ana.crawl
python -m data_ana.crawl --sources itviec topdev --max-pages 2 --max-jobs 50
python -m data_ana.crawl --config config/sites.example.json --out data/raw/jobs.csv
```

Có thể sao chép cấu hình mẫu thành config/sites.json để tùy chỉnh URL, selector, User-Agent, timeout, retry, độ trễ và giới hạn trang/tin.

| Đầu ra | Nội dung |
| --- | --- |
| data/raw/jobs.csv | Danh sách tin raw |
| data/raw/crawl_status.json | Trạng thái theo nguồn |
| data/raw/*.json | Snapshot dữ liệu |
| outputs/detail_cache/ | Cache trang chi tiết nếu được tạo |

### Enrichment và ETL riêng

```bash
python -m data_ana.collect_salary
python -m data_ana.enrich_existing --sources topcv itviec topdev

# ETL và nạp PostgreSQL
python -m data_ana.etl --input data/raw/jobs.csv

# Chỉ tạo file sạch, không ghi database
python -m data_ana.etl --input data/raw/jobs.csv --no-db

# Chọn tỷ giá và thư mục đầu ra
python -m data_ana.etl --input data/raw/jobs.csv --usd-vnd 25000 --out-dir data/processed
```

ETL tạo dữ liệu sạch, báo cáo và danh sách bản ghi bị loại. Có DATABASE_URL thì nạp PostgreSQL; dùng --no-db để chỉ xuất file.

## Mô hình dữ liệu và ETL

| Bảng PostgreSQL | Vai trò |
| --- | --- |
| companies | Danh mục công ty, tên được chuẩn hóa |
| jobs | Tin tuyển dụng, công ty, địa điểm, cấp bậc, mô tả/yêu cầu, lương và metadata |
| skills | Danh mục kỹ năng công nghệ |
| job_skills | Quan hệ nhiều-nhiều giữa tin và kỹ năng |

Schema nằm trong src/data_ana/schema.sql. Bảng jobs có ràng buộc nhận diện theo nguồn cùng ID/URL, và trường mở rộng cho ngôn ngữ lập trình, kỹ năng bổ trợ, ngoại ngữ, yêu cầu tiếng Anh, phúc lợi và bằng chứng trích xuất.

| Dữ liệu | Quy tắc |
| --- | --- |
| Văn bản/URL | Làm sạch HTML và khoảng trắng, chuẩn hóa URL để nhận diện trùng |
| Kỹ năng | Ánh xạ alias về tên chuẩn; phân biệt Java và JavaScript |
| Địa điểm | Chuẩn hóa thành phố nhưng giữ thông tin gốc |
| Thời gian | Chuẩn hóa timestamp thu thập, giữ ngày đăng nếu đọc được |
| Lương | Giữ tiền tệ và kỳ lương gốc; quy đổi khi đủ căn cứ |
| Giá trị thiếu | Giữ NULL/NaN, không thay bằng 0 |

Lương theo giờ/ngày không được suy thành lương tháng khi thiếu dữ kiện quy đổi. Quá trình ghi database dùng transaction; lỗi có thể rollback lượt nạp.

## Phân tích lương

| Nhóm | Ý nghĩa |
| --- | --- |
| A · Công khai | Lương đọc được từ tin gốc; có thể chỉ có mức sàn hoặc trần |
| B · Ước tính | Tin thiếu lương nhưng có mẫu A tương tự, đủ điều kiện |
| C · Thiếu dữ liệu | Thiếu thông tin hoặc mẫu không đáng tin; giữ NULL/NaN |

Điều kiện chính để ước tính nhóm B:

- Tin tham chiếu có khoảng lương công khai đầy đủ, thu thập trong **180 ngày**.
- Cùng nhóm vị trí, thành phố và nhóm kinh nghiệm/cấp bậc.
- Jaccard kỹ năng tối thiểu **0,2**; điểm tương đồng gồm 80% kỹ năng và 20% tiêu đề.
- Tối thiểu **3 tin từ 2 công ty**; tối đa 2 tin/công ty, tối đa 7 tin.
- Nếu IQR/median > 0,6 hoặc max/min > 3 thì không ước tính.

Lương B được gắn nhãn ước tính, có mẫu tham chiếu, không ghi đè lương gốc và không được dùng để ước tính cho tin khác. Midpoint là thống kê tham khảo, không phải thu nhập thực nhận.

## EDA và phân cụm

Chạy từ PostgreSQL hoặc CSV sạch:

```bash
python -m data_ana.analyze --database --out-dir outputs/analysis
python -m data_ana.analyze --input data/processed/jobs.csv --out-dir outputs/analysis
```

Chọn số cụm cụ thể:

```bash
python -m data_ana.analyze --input data/processed/jobs.csv --clusters 5 --out-dir outputs/analysis-k5
```

Nếu bỏ --clusters, chương trình thử k từ 2 đến tối đa 6 theo Cosine Silhouette Score. Tin được biểu diễn bằng kỹ năng Multi-hot, biến đổi TF-IDF rồi chạy K-Means với random_state=42 và n_init=20. Cụm biểu thị nhóm kỹ năng tương đồng trong mẫu, không phải nhãn nghề nghiệp được gán sẵn.

| Tệp kết quả | Nội dung |
| --- | --- |
| skills_summary.csv, companies_summary.csv, cities_summary.csv | Thống kê kỹ năng, công ty, thành phố |
| positions_summary.csv | Thống kê vị trí |
| salary_by_skill.csv, salary_by_level.csv, salary_by_city.csv | Phân tích lương |
| weekly_jobs.csv, monthly_jobs.csv, weekly_observed.csv | Tin theo thời gian |
| skills_weekly.csv, skills_monthly.csv, skill_changes.csv | Xu hướng kỹ năng |
| cluster_assignments.csv, clusters.csv | Nhãn và mô tả cụm |
| analysis_metadata.json | Thông tin chạy và kết quả chọn cụm |
| *.png | Biểu đồ khi dữ liệu phù hợp |

SQL Views định nghĩa trong src/data_ana/analytics.sql; truy vấn mẫu nằm trong sql/.

```sql
SELECT * FROM analytics_top_skills
ORDER BY job_count DESC, skill LIMIT 10;
SELECT * FROM analytics_salary_by_level ORDER BY level;
SELECT * FROM analytics_weekly_jobs ORDER BY week;
SELECT * FROM analytics_skill_changes
ORDER BY share_change_pp DESC, skill;
```

## Dashboard và CV Matching

### Streamlit

Đọc CSV:

```bash
python -m streamlit run src/data_ana/dashboard.py -- --data data/raw/jobs.csv
```

Đọc PostgreSQL và làm mới mỗi 60 giây:

```bash
python -m streamlit run src/data_ana/dashboard.py -- --source postgres --refresh-seconds 60
```

Mở http://localhost:8501. Các trang gồm Tổng quan & website, Kỹ năng & xu hướng, Lương, Công ty & vị trí, Phân cụm kỹ năng; có tab riêng theo TopCV, ITviec, TopDev và CV Matching. Bộ lọc gồm từ khóa, website, thành phố, hình thức làm việc, ngôn ngữ, kỹ năng bổ trợ, ngoại ngữ, yêu cầu tiếng Anh, phúc lợi và nhóm lương.

Nhiều lựa chọn trong một nhóm lọc khớp ít nhất một lựa chọn; các nhóm lọc khác nhau áp dụng đồng thời.

### CV Matching

| Tiêu chí | Trọng số |
| --- | ---: |
| Kỹ năng chuyên môn | 60% |
| Kinh nghiệm/cấp bậc | 15% |
| Ngoại ngữ | 15% |
| Kỹ năng bổ trợ | 10% |

Kết quả hiển thị điểm, thứ tự ưu tiên, kỹ năng khớp/thiếu và ghi chú cần kiểm tra. Điểm có thể bị giới hạn khi tin thiếu yêu cầu chi tiết hoặc hồ sơ chưa xác nhận kinh nghiệm/cấp bậc.

| Định dạng | Giới hạn |
| --- | --- |
| PDF | Tối đa 20 trang; cần lớp văn bản |
| DOCX | Đọc đoạn văn và bảng |
| TXT | UTF-8 hoặc UTF-16 |
| Dán văn bản | Tối đa 100.000 ký tự |
| Tệp upload | Tối đa 10 MB |

CV xử lý tạm trong phiên Streamlit; theo thiết kế hiện tại không ghi vào CSV, PostgreSQL hoặc log và không gửi tới API bên ngoài. Điểm phù hợp là đối chiếu theo quy tắc, **không phải xác suất trúng tuyển**. Chỉ sử dụng CV bạn có quyền xử lý.

## Metabase BI

Metabase là tùy chọn; mô-đun BI chuẩn bị SQL Views, user PostgreSQL chỉ đọc và bốn dashboard.

**Docker Compose:**

```bash
docker compose up -d db
docker compose --profile bi up -d
python -m data_ana.bi --metabase --db-host db --db-port 5432
```

Mở http://localhost:3000.

**Java:** mở hai terminal:

```bash
# Terminal 1
python -m data_ana.local_metabase

# Terminal 2
python -m data_ana.bi --metabase
```

Không commit mật khẩu BI hoặc Metabase.

## Tự động hóa và triển khai

### Scheduler

Mặc định 07:15 giờ Việt Nam:

```bash
python -m data_ana.scheduler --at 07:15
```

Chạy một lần hoặc chọn múi giờ:

```bash
python -m data_ana.scheduler --once
python -m data_ana.scheduler --at 07:15 --timezone Asia/Ho_Chi_Minh
```

### GitHub Actions

Workflow nằm ở .github/workflows/daily-crawl.yml, chạy **00:15 UTC (07:15 Việt Nam)** và hỗ trợ chạy thủ công. Workflow chạy python crawler.py, lưu snapshot/log dạng artifact trong **90 ngày**.

Muốn nạp database online, thêm secret DATABASE_URL tại Settings → Secrets and variables → Actions. Có thể cấu hình ALERT_CHANNEL, Telegram và SMTP. Log ở logs/pipeline.log; trạng thái gần nhất ở logs/latest_run.json.

### Streamlit Community Cloud

Entrypoint là streamlit_app.py, mặc định đọc snapshot CSV trong repository.

| Thiết lập | Giá trị |
| --- | --- |
| Repository | hieutoanvananh-dev/it-job-market-analysis |
| Branch | main |
| Main file | streamlit_app.py |
| Python | 3.11 |

Nếu kết nối PostgreSQL online, đặt DATABASE_URL trong App settings → Secrets và cấu hình SSL theo nhà cung cấp.

## Cấu trúc thư mục

| Đường dẫn | Vai trò |
| --- | --- |
| .github/workflows/ | Lịch GitHub Actions |
| config/ | Cấu hình crawler |
| data/raw/ | Dữ liệu thô, snapshot, trạng thái crawl |
| data/processed/ | File sạch và báo cáo ETL |
| docs/, reports/, notebooks/ | Tài liệu, báo cáo, notebook |
| logs/ | Log và trạng thái pipeline |
| outputs/ | Biểu đồ, cache chi tiết, kết quả BI |
| sql/ | Truy vấn mẫu |
| src/data_ana/ | Mã nguồn crawler, ETL, phân tích, dashboard, CV, BI |
| tests/ | Kiểm thử |
| crawler.py | Điều phối pipeline |
| streamlit_app.py | Entrypoint cloud |
| compose.yaml | PostgreSQL và Metabase |

| Module | Chức năng |
| --- | --- |
| crawl.py, sources.py | Thu thập và cấu hình nguồn |
| enrich_existing.py | Làm giàu tin |
| etl.py, database.py | Chuẩn hóa và nạp DB |
| schema.sql, analytics.sql | Schema và SQL Views |
| salary_estimation.py | Phân loại và ước tính lương |
| analyze.py, analytics.py | EDA, biểu đồ và K-Means |
| dashboard.py, analytics_dashboard.py | Dashboard |
| cv_matching.py, cv_dashboard.py | Đối chiếu CV |
| bi.py, local_metabase.py | BI |
| pipeline.py, scheduler.py | Điều phối và lịch chạy |

## Kiểm thử và xử lý sự cố

Chạy kiểm thử:

```bash
pip install -e ".[dev]"
python -m pytest -q
```

| Vấn đề | Kiểm tra |
| --- | --- |
| Database không kết nối | Kiểm tra server, database, host/port và DATABASE_URL |
| Dashboard thiếu bảng/view | Chạy ETL/pipeline với database URL hợp lệ |
| Một nguồn không có tin | Xem data/raw/crawl_status.json và logs/pipeline.log |
| PowerShell không activate venv | Gọi .venv\Scripts\python.exe trực tiếp |
| PDF không đọc được | Kiểm tra có lớp văn bản hay chỉ là ảnh scan |
| Tin lương nhóm C | Kiểm tra vị trí, thành phố, kinh nghiệm, kỹ năng và số mẫu |

## Quyền riêng tư

- Chỉ thu thập tin tuyển dụng công khai, tôn trọng robots.txt và độ trễ cấu hình.
- Không vượt cơ chế chặn/giới hạn của website.
- Không thu thập dữ liệu cá nhân nhạy cảm; không commit .env, password hoặc token.
- Kết quả phân tích mang tính tham khảo, cần đối chiếu với tin gốc.

## Nhóm thực hiện

- **Nguyễn Đình Đức Hiếu** — GitHub: [@hieutoanvananh-dev](https://github.com/hieutoanvananh-dev)
- **Nguyễn Đức Lâm**

---
<p align="center"><sub>Vietnam IT Job Market Analytics · Tài liệu tiếng Việt</sub></p>
