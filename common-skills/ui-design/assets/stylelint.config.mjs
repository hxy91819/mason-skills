// 仅对页面生效。用项目主题中实际存在的变量替换下列名字。
const roles = ["title", "body", "label", "numeric"];
const roleTokens = (part) => roles.map((role) => `--${role}-${part}`);
const typography = {
  "font-family": ["--font-ui", "--font-mono"],
  "font-size": roleTokens("size"),
  "font-weight": roleTokens("weight"),
  "line-height": roleTokens("line"),
  "letter-spacing": roleTokens("tracking"),
};
const spacing = ["--space-xs", "--space-sm", "--space-md", "--space-lg", "--panel-inset", "--field-gap"];

// 匹配整个值，防止把任意数字藏在简写或 var() 的回退里。
const variable = (names) => String.raw`var\(\s*(?:${names.join("|")})\s*\)`;
const space = `(?:0|${variable(spacing)})`;
const sequence = (value, max) => [new RegExp(`^${value}(?:\\s+${value}){0,${max - 1}}$`)];
const side = "(?:-(?:top|right|bottom|left|(?:inline|block)(?:-start|-end)?))?";
const allowed = {
  "/^font$/i": ["inherit"],
  [`/^padding${side}$/i`]: sequence(space, 4),
  [`/^margin${side}$/i`]: sequence(`(?:${space}|auto)`, 4),
  "/^(?:row-|column-)?gap$/i": sequence(space, 2),
};
for (const [property, tokens] of Object.entries(typography)) {
  allowed[`/^${property}$/i`] = ["inherit", new RegExp(`^${variable(tokens)}$`)];
}

export default {
  rules: {},
  overrides: [
    {
      files: ["src/pages/**/*.css"],
      rules: {
        // 示例项目把 ui-internal- 留给组件私有类。按项目命名约定替换或省略。
        "selector-class-pattern": [
          "^(?!ui-internal-)",
          { message: "页面请通过公开变体调整组件，避免依赖组件内部类名。" },
        ],
        "declaration-property-value-allowed-list": allowed,
        "property-disallowed-list": [...spacing, ...Object.values(typography).flat()],
      },
    },
  ],
};
