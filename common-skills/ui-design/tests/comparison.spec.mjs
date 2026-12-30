import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

test("各组前后图独立裁剪，切换视口或使用键盘不会缩放其中一张图", async ({ page }) => {
  const template = readFileSync(new URL("../assets/comparison.html", import.meta.url), "utf8");
  const image = (color) =>
    "data:image/svg+xml," +
    encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="400" height="180">
      <rect width="400" height="180" fill="${color}"/></svg>`);
  await page.setContent(
    template
      .replace(/<figure\b[\s\S]*?<\/figure>/, "$&$&")
      .replaceAll("before.png", image("navy"))
      .replaceAll("after.png", image("orange")),
  );

  const figures = page.getByRole("figure");
  await expect(figures).toHaveCount(2);
  const slider = figures.first().getByRole("slider");
  const visible = (figure) =>
    figure.evaluate((root) => {
      const [before, after] = root.querySelectorAll("img");
      const box = before.getBoundingClientRect();
      const other = after.getBoundingClientRect();
      if (
        !box.width ||
        !box.height ||
        box.width !== other.width ||
        box.height !== other.height ||
        box.x !== other.x ||
        box.y !== other.y
      ) {
        throw new Error("两张图未对齐");
      }
      // 同时检查页首两端，报告控件不应盖住截图里的导航或标题。
      return [
        [20, 16],
        [box.width - 20, 16],
        [box.width / 4, box.height / 2],
        [(box.width * 3) / 4, box.height / 2],
      ].map(([x, y]) => {
        const node = document.elementFromPoint(box.x + x, box.y + y);
        return node === before ? "前" : node === after ? "后" : "遮挡";
      });
    });

  for (const width of [393, 960]) {
    await page.setViewportSize({ width, height: 1200 });
    await slider.press("Home");
    expect(await visible(figures.first())).toEqual(["后", "后", "后", "后"]);
    await slider.press("End");
    expect(await visible(figures.first())).toEqual(["前", "前", "前", "前"]);
    expect(await visible(figures.last())).toEqual(["前", "后", "前", "后"]);
  }
});
