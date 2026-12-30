import { expect } from "@playwright/test";

// 从左到右的单列表单。每个 [data-field] 包含 label、input 和可选的 [data-field-message]。
// label 为可信样例的计算样式，inset、gap 为当前视口下预期的 CSS 像素。
export async function expectFieldStack(panel, { count, label, inset, gap }) {
  expect(count, "至少需要两个相邻字段才能验证间距").toBeGreaterThanOrEqual(2);
  await expect(panel).toBeVisible();
  const rows = await panel.evaluate(async (root) => {
    await document.fonts.ready;
    const edge = root.getBoundingClientRect().left + parseFloat(getComputedStyle(root).borderLeftWidth);
    const isVisible = (node) => node.checkVisibility({ opacityProperty: true, visibilityProperty: true });
    return Array.from(root.querySelectorAll(":scope > [data-field]"), (field, index) => {
      const visibleChild = (selector) => {
        const matches = field.querySelectorAll(selector);
        if (matches.length !== 1 || !isVisible(matches[0])) {
          throw new Error("字段 " + (index + 1) + " 应有一个可见的 " + selector);
        }
        return matches[0];
      };
      const node = visibleChild(":scope > label");
      const control = visibleChild(":scope > input");
      const content = [control, ...field.querySelectorAll(":scope > [data-field-message]")];
      if (!node.textContent.trim()) throw new Error("字段标签为空");
      const text = document.createRange();
      text.selectNodeContents(node);
      const css = getComputedStyle(node);
      const { fontFamily, fontSize, fontWeight, lineHeight, letterSpacing } = css;
      // 以最下方的可见内容为准，排除外层空白，保留对多余外距的检测。
      return {
        label: { fontFamily, fontSize, fontWeight, lineHeight, letterSpacing },
        inset: text.getBoundingClientRect().left - edge,
        top: node.getBoundingClientRect().top + parseFloat(css.borderTopWidth) + parseFloat(css.paddingTop),
        bottom: Math.max(...content.filter(isVisible).map((el) => el.getBoundingClientRect().bottom)),
      };
    });
  });

  expect(rows, "核对实测字段数，防止遗漏").toHaveLength(count);
  for (const [i, row] of rows.entries()) {
    const name = "字段 " + (i + 1);
    expect(row.label, name + " 的排版").toEqual(label);
    expect(Math.abs(row.inset - inset), name + " 的左侧缩进为 " + row.inset + "px").toBeLessThanOrEqual(1);
    if (i > 0) {
      const actual = row.top - rows[i - 1].bottom;
      expect(Math.abs(actual - gap), name + " 前的间距为 " + actual + "px").toBeLessThanOrEqual(1);
    }
  }
}
