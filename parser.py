import json
import re
from datetime import datetime, timezone, timedelta
import requests
from bs4 import BeautifulSoup

URL = "https://hoe.com.ua/page/pogodinni-vidkljuchennja"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def parse_schedule():
    response = requests.get(URL, headers=HEADERS, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    text = soup.get_text(separator="\n")

    # Витягуємо дату графіка (наприклад, 14.12.2026)
    date_match = re.search(r"(\d{2}\.\d{2}\.\d{4})", text)
    schedule_date = date_match.group(1) if date_match else ""

    # Витягуємо час оновлення з сайту (наприклад, оновлення, 17:00)
    update_match = re.search(r"оновлення,\s*(\d{2}:\d{2})", text, re.IGNORECASE)
    site_updated = update_match.group(1) if update_match else ""

    # Шукаємо всі рядки виду: "Підчерга 3.1 – 13:00-18:00; 21:00-24:00."
    queue_pattern = re.compile(r"Підчерга\s+(\d\.\d)\s*[–—-]\s*([^\n\.]+)")
    queues = {}

    for match in queue_pattern.finditer(text):
        queue_id = match.group(1)
        raw_intervals = match.group(2).strip()
        
        intervals = []
        # Знаходимо всі пари часу ЧЧ:ХХ-ЧЧ:ХХ
        for time_match in re.finditer(r"(\d{2}:\d{2})\s*[–—-]\s*(\d{2}:\d{2})", raw_intervals):
            intervals.append({
                "start": time_match.group(1),
                "end": time_match.group(2)
            })
        queues[queue_id] = intervals

    # Сортуємо підчерги по порядку (1.1, 1.2 ... 6.2)
    sorted_queues = dict(sorted(queues.items(), key=lambda x: [int(p) for p in x[0].split(".")]))

    kyiv_tz = timezone(timedelta(hours=2))
    result = {
        "date": schedule_date,
        "site_updated": site_updated,
        "parsed_at": datetime.now(kyiv_tz).strftime("%Y-%m-%d %H:%M:%S"),
        "queues": sorted_queues
    }

    with open("schedule.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    parse_schedule()
