const puppeteer = require('puppeteer');

const URLS = (process.env.TARGET_URLS || '')
  .split(',')
  .map((u) => u.trim())
  .filter(Boolean);

const TARGET_URLS =
  URLS.length > 0
    ? URLS
    : [
        'https://www.webnovel.com/book/the-sovereign-arms_37672007700921705',
        'https://www.webnovel.com/book/a-crown-of-frozen-ash_37683467600049305',
        'https://www.webnovel.com/book/calamity-pact_37458401208423405',
      ];

const INTERVAL_MS = 10000;
let shuttingDown = false;
let browserInstance = null;

async function runLinkWorker(browser, url, index) {
  const page = await browser.newPage();
  const label = `Worker-${index + 1}`;
  let reloads = 0;

  async function cycle() {
    if (shuttingDown) return;

    try {
      if (reloads === 0) {
        await page.goto(url, { waitUntil: 'load', timeout: 30000 });
      } else {
        await page.reload({ waitUntil: 'load', timeout: 30000 });
      }
      reloads += 1;
      console.log(`[${new Date().toISOString()}] [${label}] Rendered & refreshed #${reloads}: ${url}`);
    } catch (err) {
      console.error(`[${new Date().toISOString()}] [${label}] Error on ${url}: ${err.message}`);
    }

    if (!shuttingDown) {
      setTimeout(cycle, INTERVAL_MS);
    }
  }

  await cycle();
}

async function shutdown(signal) {
  if (shuttingDown) return;
  shuttingDown = true;
  console.log(`\nReceived ${signal}. Closing headless browser...`);
  if (browserInstance) {
    try {
      await browserInstance.close();
    } catch (_) {}
  }
  process.exit(0);
}

process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));

(async () => {
  browserInstance = await puppeteer.launch({
    headless: true,
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--disable-gpu',
    ],
  });

  console.log(`Running indefinitely for ${TARGET_URLS.length} links (10s after each render)...`);

  await Promise.all(
    TARGET_URLS.map((url, idx) => runLinkWorker(browserInstance, url, idx))
  );
})();