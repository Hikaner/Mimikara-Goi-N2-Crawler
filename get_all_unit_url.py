import requests
from bs4 import BeautifulSoup
import subprocess

# url = "https://www.vnjpclub.com/mimi-kara-n2-goi/"
url = "https://www.vnjpclub.com/mimi-kara-n1-goi/"

headers = {
    "User-Agent": "Mozilla/5.0"
}

res = requests.get(url, headers=headers)
res.raise_for_status()

soup = BeautifulSoup(res.text, "html.parser")

articles = soup.select("main.site-main > article")

for article in articles:
    a_tag = article.select_one("h2.gb-text-title a")
    if a_tag and a_tag.get("href"):
        link = a_tag["href"]

        # chạy crawler.py với từng url
        subprocess.run(
            ["python", "crawler.py", "--url", link],
            check=True
        )