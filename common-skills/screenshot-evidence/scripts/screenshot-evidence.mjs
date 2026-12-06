import { mkdir, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { join, resolve } from "node:path";

const viewports = { desktop: { width: 1440, height: 1000 }, mobile: { width: 390, height: 844 } };
const readMethods = new Set(["GET", "HEAD", "OPTIONS"]);

async function settle(page) {
  await page.waitForFunction(() => {
    const visible = (image) => {
      const rect = image.getBoundingClientRect();
      return rect.bottom > 0 && rect.right > 0 && rect.top < innerHeight && rect.left < innerWidth;
    };
    return (
      document.fonts.status === "loaded" &&
      [...document.images].every((image) => !visible(image) || image.complete)
    );
  });
  await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all(
      [...document.images]
        .filter((image) => image.complete && image.naturalWidth > 0)
        .map((image) => image.decode().catch(() => {})),
    );
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  });
}

async function clippedBox(anchor, { width, height }) {
  const box = await anchor.boundingBox();
  if (!box) throw new Error("Annotation element is hidden");
  const x = Math.max(0, Math.floor(box.x));
  const y = Math.max(0, Math.floor(box.y));
  const w = Math.min(width, Math.ceil(box.x + box.width)) - x;
  const h = Math.min(height, Math.ceil(box.y + box.height)) - y;
  if (w <= 0 || h <= 0) throw new Error("Annotation element is outside the viewport");
  return [x, y, w, h];
}

async function captureState(page, session, directory, shots, options) {
  const { id, title = id, ready, waitForReady, anchor, container, offsets, sections = false } = options;
  if (!/^[a-z0-9][a-z0-9-]*$/.test(id)) throw new Error(`Invalid capture ID: ${id}`);
  if (ready) await ready.waitFor({ state: "visible" });
  await waitForReady?.(page);
  await settle(page);

  const scroller = container ?? page.locator(":root");
  let positions = offsets ?? [null];
  if (sections) {
    const { height, end } = await scroller.evaluate((node) => ({
      height: node.clientHeight,
      end: Math.max(0, node.scrollHeight - node.clientHeight),
    }));
    const step = Math.max(1, Math.floor(height * 0.8));
    positions = Array.from({ length: Math.ceil(end / step) + 1 }, (_, i) =>
      Math.min(i * step, end),
    );
  }

  const captures = [];
  for (const [index, offset] of positions.entries()) {
    if (offset !== null) {
      await scroller.evaluate((node, top) => node.scrollTo({ top, behavior: "instant" }), offset);
      await settle(page);
    }
    const shotId = index === 0 ? id : `${id}-scroll-${index}`;
    const viewport = page.viewportSize();
    const scroll = await page.evaluate(() => ({ x: scrollX, y: scrollY }));
    if (container) {
      scroll.container = await container.evaluate((node) => ({
        x: node.scrollLeft,
        y: node.scrollTop,
      }));
    }
    const img = join(directory, `${shotId}.png`);
    const png = await page.screenshot({ animations: "disabled", caret: "hide", scale: "css" });
    const box = anchor && index === 0 ? await clippedBox(anchor, viewport) : undefined;
    await writeFile(img, png, { flag: "wx" });
    const url = new URL(page.url());
    const shot = {
      id: shotId,
      title,
      ...session,
      path: url.pathname,
      viewport,
      scroll,
      img,
      box,
    };
    shots.push(shot);
    captures.push(shot);
  }
  return captures;
}

export function comparisonEvidence(before, after, id) {
  const left = before.shots.find((shot) => shot.id === id);
  const right = after.shots.find((shot) => shot.id === id);
  if (!left || !right) throw new Error(`Missing comparison image: ${id}`);
  for (const field of ["role", "surface", "viewport", "scroll"]) {
    if (JSON.stringify(left[field]) !== JSON.stringify(right[field])) {
      throw new Error(`Comparison ${field} differs: ${id}`);
    }
  }
  return {
    page: { id, title: right.title, before: left.img, after: right.img },
    finding: { page: id, beforeBox: left.box, afterBox: right.box },
  };
}

export async function withScreenshots(
  { playwrightFrom, baseURL, target = "local", outputDir, version, data, clock },
  scenario,
) {
  if (!["local", "remote"].includes(target)) throw new Error(`Unknown capture target: ${target}`);
  const entry = new URL(baseURL);
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(entry.hostname);
  const remote = target === "remote" || !loopback;
  const require = createRequire(resolve(playwrightFrom, "package.json"));
  const packageName = ["@playwright/test", "playwright"].find((name) => {
    try {
      require.resolve(name);
      return true;
    } catch (error) {
      if (error.code !== "MODULE_NOT_FOUND") throw error;
      return false;
    }
  });
  if (!packageName) throw new Error("Playwright is missing from the selected workspace");
  const { chromium } = require(packageName);
  const directory = resolve(outputDir);
  await mkdir(directory, { recursive: true });
  const browser = await chromium.launch();
  const shots = [];
  const blockedRequests = new Set();
  try {
    async function openSession({ role, surface = "desktop", login, authRequests = [], contextOptions } = {}) {
      if (!Object.hasOwn(viewports, surface)) throw new Error(`Unknown viewport preset: ${surface}`);
      const context = await browser.newContext({
        baseURL,
        viewport: viewports[surface],
        deviceScaleFactor: 1,
        reducedMotion: "reduce",
        ...contextOptions,
        ...(remote ? { serviceWorkers: "block" } : {}),
      });
      let loggingIn = false;
      if (remote) {
        const auth = authRequests.map(({ url, method }) => ({ url: new URL(url, baseURL).href, method }));
        await context.route("**/*", async (route) => {
          const request = route.request();
          const url = new URL(request.url());
          const method = request.method();
          if (readMethods.has(method)) return route.continue();
          if (loggingIn && auth.some((entry) => entry.method === method && entry.url === url.href)) {
            const response = await route.fetch({ maxRedirects: 0 });
            // Keep a login redirect from replaying the request body elsewhere.
            if (response.status() >= 300 && response.status() < 400) {
              await response.dispose();
              blockedRequests.add(`${method} ${url.origin}${url.pathname} (redirect)`);
              return route.abort("blockedbyclient");
            }
            try {
              return await route.fulfill({ response });
            } finally {
              await response.dispose();
            }
          }
          blockedRequests.add(`${method} ${url.origin}${url.pathname}`);
          return route.abort("blockedbyclient");
        });
        await context.routeWebSocket("**/*", async (socket) => {
          const url = new URL(socket.url());
          blockedRequests.add(`WebSocket ${url.origin}${url.pathname}`);
          await socket.close();
        });
      }

      const page = await context.newPage();
      page.setDefaultTimeout(15_000);
      if (clock) await page.clock.setFixedTime(new Date(clock));
      try {
        loggingIn = true;
        await login?.(page);
      } finally {
        loggingIn = false;
      }
      return {
        page,
        capture: (options) => captureState(page, { role, surface }, directory, shots, options),
      };
    }

    await scenario({ openSession });
    const manifest = {
      target: remote ? "remote" : "local",
      origin: entry.origin,
      version,
      data,
      clock,
      blockedRequests: [...blockedRequests].sort(),
      shots,
    };
    await writeFile(join(directory, "captures.json"), JSON.stringify(manifest, null, 2) + "\n", {
      flag: "wx",
    });
    return manifest;
  } finally {
    await browser.close();
  }
}
