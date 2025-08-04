import asyncio
import json
import csv
import sys
import random
import time
from typing import List, Dict
from datetime import datetime
from urllib.parse import quote
from playwright.async_api import async_playwright
from loguru import logger


class SimpleLinkCollector:
    """Простой сборщик ссылок из поисковой выдачи"""

    def __init__(self, headless=False):
        self.browser = None
        self.context = None
        self.page = None
        self.headless = headless

        # User-Agent'ы
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0"
        ]

    async def start_browser(self):
        logger.info("🚀 Запуск браузера...")
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-web-security"
            ]
        )

        user_agent = random.choice(self.user_agents)
        self.context = await self.browser.new_context(
            user_agent=user_agent,
            viewport={"width": 1366, "height": 768},
            locale="ru-RU"
        )
        self.page = await self.context.new_page()
        logger.info("✅ Браузер готов")

    async def collect_links(self, query: str, max_results: int = 20) -> List[Dict[str, str]]:
        try:
            logger.info(f"🔍 Поиск: {query}")

            # Переход сразу на страницу поиска
            search_url = f"https://yandex.ru/search/?text={quote(query)}"
            await self.page.goto(search_url)
            await asyncio.sleep(random.uniform(2, 4))

            results = []
            search_items = await self.page.query_selector_all(".serp-item, .organic, [data-cid]")

            for i, item in enumerate(search_items[:max_results]):
                try:
                    title_elem = await item.query_selector("h3, .organic__title, a.Link")
                    title = await title_elem.inner_text() if title_elem else ""

                    link_elem = await item.query_selector("a[href]")
                    url = await link_elem.get_attribute("href") if link_elem else ""

                    snippet_elem = await item.query_selector(".text-container, .organic__text, .snippet")
                    snippet = await snippet_elem.inner_text() if snippet_elem else ""

                    if title and url and not any(skip in url for skip in ['yandex.ru', 'ya.ru']):
                        results.append({
                            "position": len(results) + 1,
                            "title": title.strip(),
                            "url": url.strip(),
                            "snippet": snippet.strip()
                        })

                except Exception as e:
                    logger.debug(f"Ошибка обработки элемента {i}: {e}")
                    continue

            logger.info(f"📄 Собрано {len(results)} ссылок")
            return results

        except Exception as e:
            logger.error(f"❌ Ошибка при сборе ссылок: {e}")
            return []

    async def close(self):
        if self.browser:
            await self.browser.close()
            logger.info("🔒 Браузер закрыт")


def save_to_txt(results: List[Dict], filename: str = None):
    if not filename:
        filename = f"links_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        for r in results:
            f.write(f"{r['position']}. {r['title']}\n{r['url']}\n{r['snippet']}\n\n")
    print(f"💾 Ссылки сохранены в {filename}")


async def main():
    logger.remove()
    logger.add(sys.stdout, level="INFO", format="<green>{time:HH:mm:ss}</green> | {level} | {message}")

    if len(sys.argv) < 2:
        print("Использование: python simple_link_collector.py 'запрос'")
        sys.exit(1)

    query = sys.argv[1]
    max_results = 20
    if "--max" in sys.argv:
        max_results = int(sys.argv[sys.argv.index("--max") + 1])

    collector = SimpleLinkCollector(headless=False)  # ставь True, если нужно без окна

    try:
        await collector.start_browser()
        results = await collector.collect_links(query, max_results)
        if results:
            save_to_txt(results)
        else:
            print("❌ Ссылки не найдены")
    finally:
        await collector.close()


if __name__ == "__main__":
    asyncio.run(main())
