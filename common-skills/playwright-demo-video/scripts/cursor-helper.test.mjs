// Run with node --test from a project that has @playwright/test and Chromium.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import test from "node:test";
import { CURSOR_INIT_SCRIPT, DemoActor } from "./cursor-helper.mjs";

const { chromium } = createRequire(resolve("package.json"))("@playwright/test");

test("tutorial highlights cover the pause before a click and the saved result", async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXECUTABLE_PATH });
  try {
    const page = await browser.newPage();
    await page.addInitScript(CURSOR_INIT_SCRIPT);
    await page.goto("data:text/html,<button>Save</button><p hidden>Saved</p>");
    const actor = new DemoActor(page, "desktop");
    const button = page.getByRole("button");
    const result = page.getByText("Saved", { exact: true });
    await button.evaluate((el) => {
      el.onclick = () => {
        el.dataset.highlighted = String(!!document.querySelector(".__demo-spotlight"));
        el.nextElementSibling.hidden = false;
      };
    });

    await actor.humanClick(button, { pauseBeforeMs: 1200 });
    assert.equal(await button.getAttribute("data-highlighted"), "true");

    const box = page.locator(".__demo-spotlight").last();
    const hold = actor.spotlight(result);
    await box.waitFor({ state: "visible", timeout: 2000 });
    await actor.dwell(1900);
    const frame = await box.boundingBox();
    const target = await result.boundingBox();
    await hold;
    assert.ok(frame && frame.y <= target.y && frame.y + frame.height >= target.y + target.height);
    await box.waitFor({ state: "detached", timeout: 1000 });

    await actor.humanClick(button, { highlight: false });
    assert.equal(await button.getAttribute("data-highlighted"), "false");
  } finally {
    await browser.close();
  }
});
