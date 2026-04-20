from playwright.async_api import async_playwright
import asyncio

class SearchService:
    def __init__(self):
        self.browser_args = ["--no-sandbox", "--disable-setuid-sandbox"]

    async def search_sxodim(self, query: str = "") -> str:
        """
        Searches for events on sxodim.com/almaty.
        If query is provided, it tries to filter (simplified for now).
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=self.browser_args)
            page = await browser.new_page()
            url = "https://sxodim.com/almaty"
            if query:
                # Simplified: just go to the main page and let the agent filter
                # Or try to search if there's a search param
                pass
            
            await page.goto(url, wait_until="networkidle")
            
            # Extract event links and titles
            # Based on common structure observed
            events = await page.evaluate('''() => {
                const links = Array.from(document.querySelectorAll('a[href*="/event/"]'));
                return links.slice(0, 10).map(a => ({
                    title: a.innerText.trim(),
                    url: a.href
                })).filter(e => e.title.length > 5);
            }''')
            
            await browser.close()
            
            if not events:
                return "Мероприятия на sxodim.com не найдены."
            
            result = "Мероприятия в Алматы (sxodim.com):\n"
            for e in events:
                result += f"- {e['title']}: {e['url']}\n"
            return result

    async def search_kino(self, query: str = "") -> str:
        """
        Searches for movies on kino.kz.
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=self.browser_args)
            page = await browser.new_page()
            await page.goto("https://kino.kz/ru/movie", wait_until="networkidle")
            
            movies = await page.evaluate('''() => {
                const links = Array.from(document.querySelectorAll('a[href*="/ru/movie/"]'));
                const uniqueMovies = new Map();
                links.forEach(a => {
                    const title = a.innerText.trim();
                    if (title && title.length > 2 && !uniqueMovies.has(a.href)) {
                        uniqueMovies.set(a.href, title);
                    }
                });
                return Array.from(uniqueMovies.entries()).slice(0, 10).map(([url, title]) => ({
                    title, url
                }));
            }''')
            
            await browser.close()
            
            if not movies:
                return "Фильмы на kino.kz не найдены."
                
            result = "Сейчас в кино (kino.kz):\n"
            for m in movies:
                result += f"- {m['title']}: {m['url']}\n"
            return result

    async def search_ticketon(self, query: str = "") -> str:
        """
        Searches for tickets on ticketon.kz.
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=self.browser_args)
            page = await browser.new_page()
            await page.goto("https://ticketon.kz/almaty", wait_until="networkidle")
            
            events = await page.evaluate('''() => {
                const elements = Array.from(document.querySelectorAll('a[href*="/event/"]'));
                return elements.slice(0, 10).map(a => ({
                    title: a.getAttribute('title') || a.innerText.trim(),
                    url: a.href
                })).filter(e => e.title.length > 3);
            }''')
            
            await browser.close()
            
            if not events:
                return "События на ticketon.kz не найдены."
            
            result = "Билеты и события (ticketon.kz):\n"
            for e in events:
                result += f"- {e['title']}: {e['url']}\n"
            return result

# Singleton instance
search_service = SearchService()
