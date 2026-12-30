import { expect } from "@playwright/test";

// 示例为从左到右的单列面板，每个 [data-field] 由纯文字 label 和末尾的输入框组成。
// label 为可信样例的计算样式，inset、gap 为当前视口下预期的 CSS 像素。
export async function expectFieldStack(panel, { count, label, inset, gap }) {
  expect(count, "至少需要两个相邻字段才能验证间距").toBeGreaterThanOrEqual(2);
  await expect(panel).toBeVisible();
  const rows = await panel.evaluate(async (root) => {
    await document.fonts.ready;
    const edge = root.getBoundingClientRect().left + parseFloat(getComputedStyle(root).borderLeftWidth);
    return Array.from(root.querySelectorAll(":scope > [data-field]"), (field, index) => {
      const visibleChild = (selector) => {
        const matches = field.querySelectorAll(selector);
        if (
          matches.length !== 1 ||
          !matches[0].checkVisibility({ opacityProperty: true, visibilityProperty: true })
        ) {
          throw new Error("字段 " + (index + 1) + " 应有一个可见的 " + selector);
        }
        return matches[0];
      };
      const node = visibleChild(":scope > label");
      const control = visibleChild(":scope > input");
      if (!node.textContent.trim()) throw new Error("字段标签为空");
      const text = document.createRange();
      text.selectNodeContents(node);
      const css = getComputedStyle(node);
      const { fontFamily, fontSize, fontWeight, lineHeight, letterSpacing } = css;
      // 外层字段的边界可能包含空白。量上一控件下缘到下一标签内容框上缘。
      return {
        label: { fontFamily, fontSize, fontWeight, lineHeight, letterSpacing },
        inset: text.getBoundingClientRect().left - edge,
        top: node.getBoundingClientRect().top + parseFloat(css.borderTopWidth) + parseFloat(css.paddingTop),
        bottom: control.getBoundingClientRect().bottom,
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
