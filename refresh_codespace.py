import asyncio
import os
import signal
from datetime import datetime, timezone

from playwright.async_api import async_playwright


DEFAULT_URLS = (
    "https://www.webnovel.com/book/the-sovereign-arms_37672007700921705",
    "https://www.webnovel.com/book/a-crown-of-frozen-ash_37683467600049305",
)
REFRESH_INTERVAL_SECONDS = float(os.getenv("REFRESH_INTERVAL_SECONDS", "10"))
NAVIGATION_TIMEOUT_MS = 30_000

if REFRESH_INTERVAL_SECONDS <= 0:
    raise ValueError("REFRESH_INTERVAL_SECONDS must be greater than zero")


def target_urls():
    configured_urls = os.getenv("TARGET_URLS", "")
    urls = tuple(url.strip() for url in configured_urls.split(",") if url.strip())
    return urls or DEFAULT_URLS


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


async def run_link_worker(browser, url, index, stop_event):
    page = await browser.new_page()
    label = f"Worker-{index + 1}"
    reloads = 0

    try:
        while not stop_event.is_set():
            try:
                if reloads == 0:
                    await page.goto(
                        url, wait_until="load", timeout=NAVIGATION_TIMEOUT_MS
                    )
                else:
                    await page.reload(
                        wait_until="load", timeout=NAVIGATION_TIMEOUT_MS
                    )
                reloads += 1
                print(
                    f"[{timestamp()}] [{label}] Rendered & refreshed "
                    f"#{reloads}: {url}",
                    flush=True,
                )
            except Exception as error:
                print(
                    f"[{timestamp()}] [{label}] Error on {url}: {error}",
                    flush=True,
                )

            try:
                await asyncio.wait_for(
                    stop_event.wait(), timeout=REFRESH_INTERVAL_SECONDS
                )
            except asyncio.TimeoutError:
                pass
    finally:
        await page.close()


async def main():
    urls = target_urls()
    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    for stop_signal in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(stop_signal, stop_event.set)

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
        )
        print(
            f"Running headless Chrome for {len(urls)} links "
            f"({REFRESH_INTERVAL_SECONDS:g}s after each render)...",
            flush=True,
        )

        workers = [
            asyncio.create_task(run_link_worker(browser, url, index, stop_event))
            for index, url in enumerate(urls)
        ]
        await stop_event.wait()
        print("\nStopping workers and closing headless Chrome...", flush=True)
        for worker in workers:
            worker.cancel()
        await asyncio.gather(*workers, return_exceptions=True)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
