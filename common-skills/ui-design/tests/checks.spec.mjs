import { expect, test } from "@playwright/test";
import { ESLint } from "eslint";
import stylelint from "stylelint";
import cssConfig from "../assets/stylelint.config.mjs";
import jsxConfig from "../assets/eslint.config.mjs";
import { expectFieldStack } from "../assets/field-stack.mjs";

async function cssErrors(declarations, codeFilename = "src/pages/form.css", selector = ".field") {
  const result = await stylelint.lint({
    code: selector + " { " + declarations + " }",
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

test("页面可以排布组件，内部样式由组件维护", async () => {
  const errors = (file, selector) => cssErrors("gap: var(--space-sm)", file, selector);
  const page = "src/pages/list.css";
  const internal = ".toolbar .ui-internal-button-icon:hover";
  expect(await errors(page, internal)).toMatchObject([{ rule: "selector-class-pattern" }]);
  expect(await errors(page, ".toolbar .action")).toEqual([]);
  expect(await errors("src/ui/button.css", internal)).toEqual([]);
});

test("页面复用公共按钮，组件内部可使用原生或底层按钮", async () => {
  const eslint = new ESLint({
    overrideConfigFile: true,
    overrideConfig: [
      { files: ["src/**/*.jsx"], languageOptions: { parserOptions: { ecmaFeatures: { jsx: true } } } },
      ...jsxConfig,
    ],
  });
  const rules = async (code, filePath = "src/pages/list.jsx") => {
    const [result] = await eslint.lintText(code, { filePath });
    expect(result.fatalErrorCount).toBe(0);
    return result.messages.map((message) => message.ruleId);
  };
  expect(await rules("<button />")).toEqual(["no-restricted-syntax"]);
  expect(await rules("<Button style={{gap: 7}} />")).toEqual(["no-restricted-syntax"]);
  expect(await rules('import { Button } from "@/ui"; <Button variant="primary" />')).toEqual([]);
  expect(await rules('import { Calendar } from "@vendor/ui"')).toEqual([]);
  expect(await rules("<button />", "src/ui/button.jsx")).toEqual([]);
  for (const code of [
    'import { Button as Action } from "@vendor/ui"',
    'import Action from "@vendor/ui/button"',
    'import Action from "@vendor/ui/button/index.js"',
  ]) {
    expect(await rules(code), code).toEqual(["no-restricted-imports"]);
    expect(await rules(code, "src/ui/button.jsx"), code).toEqual([]);
  }
});

const labelStyle = {
  fontFamily: "sans-serif",
  fontSize: "14px",
  fontWeight: "500",
  lineHeight: "20px",
  letterSpacing: "normal",
};

test("筛选页和编辑页共用字段，错误提示换行后仍保留字段间距", async ({ page: filter, context }) => {
  const edit = await context.newPage();
  const field = (id, label, message = "") => `
    <div data-field>
      <label for="${id}">${label}</label>
      <input id="${id}" ${message ? `aria-invalid="true" aria-describedby="${id}-error"` : ""}>
      ${message ? `<div data-field-message id="${id}-error">${message}</div>` : ""}
    </div>`;
  const error = "请输入完整的电子邮件地址，以便收到后续的申请进度通知";
  const styles = `
    <style>
      section { display: grid; padding: 16px; gap: 12px }
      label, input { display: block }
      label { font: 500 14px/20px sans-serif }
      [data-field-message] { font: 14px/20px sans-serif }
    </style>`;
  const check = (page) =>
    expectFieldStack(page.locator("section"), {
      count: 2,
      inset: 16,
      gap: 12,
      label: labelStyle,
    });
  await filter.setContent(`${styles}<section>${field("query", "邮箱")}${field("name", "姓名")}</section>`);
  await edit.setContent(
    `${styles}<section>${field("email", "邮箱", error)}${field("contact", "联系人")}</section>`,
  );
  for (const page of [filter, edit]) {
    await page.setViewportSize({ width: 320, height: 640 });
    await page.getByText("邮箱", { exact: true }).click();
    await expect(page.getByRole("textbox", { name: "邮箱" })).toBeFocused();
    await check(page);
  }
  await expect(edit.getByRole("textbox", { name: "邮箱" })).toHaveAccessibleDescription(error);
  expect(await edit.getByText(error).evaluate((el) => el.offsetHeight)).toBeGreaterThan(20);

  const drift = await edit.addStyleTag({ content: "[data-field-message] { margin-bottom: 8px }" });
  await expect(check(edit)).rejects.toThrow();
  await check(filter);
  await drift.evaluate((el) => el.remove());
  await check(edit);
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
  const check = (inset) => expectFieldStack(panel, { count: 2, label: labelStyle, inset, gap: 12 });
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
