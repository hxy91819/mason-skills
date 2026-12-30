import { expect, test } from "@playwright/test";
import { measurePage } from "../assets/page-audit.mjs";

test("每个视口独立统计文字角色，保留普通小字和可定位的例子", async ({ page }) => {
  await page.setContent(`
    <!doctype html><style>
      main { font: 400 14px sans-serif }
      h1 { font: 600 32px sans-serif }
      @media (max-width: 600px) { h1 { font-size: 24px } }
      input { font: 400 16px sans-serif }
      small { font-size: 11px }
    </style>
    <header style="font-size: 42px">站点</header>
    <main>
      <h1>列表</h1><div style="font-size: 40px"><span style="font-size: 14px">内容</span></div>
      <input type="search" placeholder="按名称搜索">
      <p hidden style="font-size: 22px">收起</p>
      <div style="opacity: 0"><b style="font-size: 20px">隐藏</b></div>
      <div class="logo"><small>署名</small></div><small>用户甲的记录</small>
    </main>`);
  const main = page.getByRole("main");
  for (const [width, title] of [[1440, 32], [393, 24]]) {
    await page.setViewportSize({ width, height: 800 });
    const result = await measurePage(main, { excludeText: ".logo" });
    expect(result.sizes).toEqual([11, 14, 16, title]);
    expect(result.weights).toEqual([400, 600]);
    const tiny = result.samples.find((item) => item.size === 11);
    expect(tiny.count).toBe(1);
    await expect(main.locator(tiny.selector)).toHaveText("用户甲的记录");
    expect(JSON.stringify(result)).not.toContain("用户甲");
  }
});

test("区分表格内部滚动与整页横向溢出，排除文字不影响页面测量", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.setContent(`
    <!doctype html><style>body { margin: 0 } section { overflow: auto } table { width: 720px }</style>
    <main>订单<section><table><tr><td>金额</td></tr></table></section></main>`);
  const measure = () => measurePage(page.getByRole("main"), { excludeText: "table" });
  expect((await measure()).overflowPx).toBe(0);
  const drift = await page.addStyleTag({ content: "section { overflow: visible }" });
  expect((await measure()).overflowPx).toBe(360);
  await drift.evaluate((node) => node.remove());
  expect((await measure()).overflowPx).toBe(0);
});

test("没有可测文字时暴露覆盖缺口", async ({ page }) => {
  await page.setContent("<main><p hidden>未加载</p><div>品牌</div></main>");
  await expect(measurePage(page.locator("main"), { excludeText: "div" })).rejects.toThrow(/可测文字/);
});

test("搜索框区分提示与输入值，非文字控件的默认值不算字号", async ({ page }) => {
  await page.setContent(`
    <style>
      input { font-size: 16px }
      input::placeholder { font-size: 13px }
      input[type=checkbox], input[type=range] { font-size: 20px }
    </style>
    <main><input type="checkbox"><input type="range"><input type="search" placeholder="搜索"></main>`);
  const main = page.getByRole("main");
  expect((await measurePage(main)).sizes).toEqual([13]);
  await page.getByRole("searchbox").fill("测试记录");
  const result = await measurePage(main);
  expect(result.sizes).toEqual([16]);
  expect(JSON.stringify(result)).not.toContain("测试记录");
});

test("同一字号的不同字体栈分别定位，回退列表仍是一套栈", async ({ page }) => {
  await page.setContent(`
    <main style="font: 400 14px system-ui, sans-serif">
      <p>任务</p><p>状态</p><code style="font-family: monospace">ID</code>
    </main>`);
  const result = await measurePage(page.locator("main"));
  expect(result.sizes).toEqual([14]);
  expect(result.stacks).toHaveLength(2);
  expect(result.samples.find((item) => item.stack.includes("system-ui")).count).toBe(2);
  expect(result.samples.find((item) => item.stack === "monospace").count).toBe(1);
});

test("手机把桌面布局整体缩小时，零溢出仍能看出视口不符", async ({ browser }) => {
  const page = await browser.newPage({ isMobile: true, viewport: { width: 393, height: 852 } });
  try {
    const measure = async (meta) => {
      await page.setContent(`<!doctype html>${meta}<main>订单列表</main>`);
      return measurePage(page.getByRole("main"));
    };
    const scaled = await measure("");
    expect(scaled.overflowPx).toBe(0);
    expect(scaled.layoutWidth).toBeGreaterThan(393);
    expect(scaled.scale).toBeLessThan(1);

    const responsive = await measure('<meta name="viewport" content="width=device-width,initial-scale=1">');
    expect(responsive).toMatchObject({ layoutWidth: 393, scale: 1, overflowPx: 0 });
  } finally {
    await page.close();
  }
});
