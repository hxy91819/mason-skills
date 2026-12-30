// 传入当前场景已就绪的 Playwright Locator。排除项只影响排版统计。
export async function measurePage(scope, { excludeText = "" } = {}) {
  return scope.evaluate(async (root, exclude) => {
    await document.fonts.ready;
    const samples = new Map();
    const hasText = (element) => {
      if (element.matches("select")) return element.selectedOptions.length > 0;
      if (element.matches("input, textarea")) {
        if (["checkbox", "radio", "range", "color", "file", "image"].includes(element.type)) return false;
        return !!(element.value || element.matches(":placeholder-shown, input[type=submit], input[type=reset]"));
      }
      return Array.from(element.childNodes).some((node) => node.nodeType === Node.TEXT_NODE && node.data.trim());
    };
    // 仅给出当前状态下的相对位置，避免将用户文本、输入值或业务 ID 写入报告。
    const selector = (element) => {
      const parts = [];
      for (let node = element; node !== root; node = node.parentElement) {
        const index = Array.prototype.indexOf.call(node.parentElement.children, node) + 1;
        parts.unshift(`${node.localName}:nth-child(${index})`);
      }
      return [":scope", ...parts].join(" > ");
    };
    for (const el of [root, ...root.querySelectorAll("*")]) {
      if (!hasText(el) || el.matches("option, optgroup, script, style") || (exclude && el.closest(exclude))) continue;
      if (!el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
      const style = getComputedStyle(el, el.matches(":placeholder-shown") ? "::placeholder" : null);
      const size = parseFloat(style.fontSize);
      const weight = Number(style.fontWeight);
      const stack = style.fontFamily;
      const key = `${size}/${weight}/${stack}`;
      if (!samples.has(key)) samples.set(key, { size, weight, stack, count: 0, selector: selector(el) });
      samples.get(key).count++;
    }
    if (!samples.size) throw new Error("没有可测文字，请核对页面状态、范围和排除项");
    const rows = [...samples.values()];
    const unique = (key) => [...new Set(rows.map((row) => row[key]))].sort((a, b) => a - b);
    const doc = document.documentElement;
    return {
      stacks: [...new Set(rows.map((row) => row.stack))],
      sizes: unique("size"),
      weights: unique("weight"),
      samples: rows,
      layoutWidth: doc.clientWidth,
      scale: window.visualViewport?.scale,
      overflowPx: Math.max(0, doc.scrollWidth - doc.clientWidth),
    };
  }, excludeText);
}
