import { expect, test } from "@playwright/test";
import { ESLint } from "eslint";
import stylelint from "stylelint";
import cssConfig from "../assets/stylelint.config.mjs";
import jsxConfig from "../assets/eslint.config.mjs";
import { expectFieldStack } from "../assets/field-stack.mjs";

async function cssErrors(declarations, codeFilename = "src/pages/form.css") {
  const result = await stylelint.lint({
    code: ".field { " + declarations + " }",
    codeFilename,
    config: cssConfig,
  });
  return result.results[0].warnings.filter((item) => item.severity === "error");
}

test("页面只能消费选定的排版和间距，共用层可以定义值", async () => {
  for (const declaration of [
    "font: 600 14px/1.5 sans-serif",
    "font-family: serif",
    "font-size: 13px",
    "font-weight: 650",
    "line-height: 1.4",
    "letter-spacing: 1px",
    "padding: var(--space-sm) 3px",
    "margin-block-start: 1rem",
    "column-gap: 7px",
    "gap: var(--made-up)",
    "font-size: var(--label-size, 13px)",
    "--panel-inset: 17px",
    "--label-weight: 900",
    "font-weight: var(--title-size)",
    "padding-inline-end: 8px",
  ]) {
    expect(await cssErrors(declaration), declaration).toHaveLength(1);
  }
  expect(
    await cssErrors(`
    font-size: var( --label-size ); font-weight: inherit; margin: 0 auto; margin-trim: block;
    padding-inline: 0 var(--panel-inset); gap: var(--field-gap) var(--space-sm);
  `),
  ).toEqual([]);
  expect(await cssErrors("--panel-inset: 1rem; gap: 12px", "src/ui/theme.css")).toEqual([]);
});

test("页面使用共用按钮，共用层可以实现原生按钮", async () => {
  const eslint = new ESLint({
    overrideConfigFile: true,
    overrideConfig: [
      { files: ["src/**/*.jsx"], languageOptions: { parserOptions: { ecmaFeatures: { jsx: true } } } },
      ...jsxConfig,
    ],
  });
  const errors = async (code, filePath = "src/pages/list.jsx") => {
    const [result] = await eslint.lintText(code, { filePath });
    expect(result.fatalErrorCount).toBe(0);
    return result.errorCount;
  };
  expect(await errors("<button />")).toBe(1);
  expect(await errors("<Button style={{gap: 7}} />")).toBe(1);
  expect(await errors("<Button />")).toBe(0);
  expect(await errors("<button />", "src/ui/button.jsx")).toBe(0);
});

test("允许窄屏换行，拒绝错误角色、重复内距、叠加外距和漏测", async ({ page }) => {
  await page.setContent(`
    <style>
      :root { --label-size: 14px; --body-size: 16px; --panel-inset: 1rem; --field-gap: 12px }
      section { display: grid; border: 1px solid; padding: var(--panel-inset); gap: var(--field-gap) }
      label { display: block; font: 500 var(--label-size)/20px sans-serif }
      input { display: block }
      @media (min-width: 600px) { :root { --panel-inset: 1.5rem } }
    </style>
    <section>
      <div data-field><label for="contact">收件人姓名与联系方式（如需修改，请使用常用联系方式）</label><input id="contact"></div>
      <div data-field><label for="address">地址</label><input id="address"></div>
    </section>
  `);
  const panel = page.locator("section");
  const label = {
    fontFamily: "sans-serif",
    fontSize: "14px",
    fontWeight: "500",
    lineHeight: "20px",
    letterSpacing: "normal",
  };
  const check = (inset) => expectFieldStack(panel, { count: 2, label, inset, gap: 12 });
  await page.setViewportSize({ width: 960, height: 700 });
  await check(24);
  await page.setViewportSize({ width: 320, height: 640 });
  await check(16);
  expect(
    await panel
      .locator("label")
      .first()
      .evaluate((el) => el.offsetHeight),
  ).toBeGreaterThan(20);

  for (const declaration of [
    "font-size: var(--body-size)",
    "padding-inline-start: var(--panel-inset)",
    "margin-top: var(--field-gap)",
    "visibility: hidden",
  ]) {
    expect(await cssErrors(declaration)).toEqual([]);
    const override = await page.addStyleTag({
      content: "[data-field] + [data-field] label {" + declaration + "}",
    });
    await expect(check(16), declaration).rejects.toThrow();
    await override.evaluate((el) => el.remove());
  }
  await check(16);
  await panel
    .locator("[data-field]")
    .last()
    .evaluate((el) => el.remove());
  await expect(check(16)).rejects.toThrow();
});
