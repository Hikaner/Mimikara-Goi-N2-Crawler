# Mimikara Goi Crawler

Crawler lấy dữ liệu từ vựng Mimikara Goi từ VNJP Club và xuất ra JSON.

## Yêu cầu

- Python 3.10+

## Cài đặt

```bash
pip install -r requirements.txt
```

## Cách dùng

### 1) Crawl 1 URL

```bash
python crawler.py --url "https://www.vnjpclub.com/..." -o output/result.json
```

### 2) Parse từ file HTML local

```bash
python crawler.py --html-file sample/page.html -o output/result.json
```

### 3) Crawl toàn bộ unit từ trang danh sách

Chỉnh URL trong `get_all_unit_url.py`, sau đó chạy:

```bash
python get_all_unit_url.py
```

## Đầu ra

- Mặc định: thư mục `output/`
- JSON gồm các trường chính: `source_url`, `title`, `audio`, `total_items`, `items`

