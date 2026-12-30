// 适用于已有共用按钮、且页面通过组件参数表达样式的项目。
// 将示例包名和导入路径换成项目实际使用的入口。
const buttonMessage = "页面请从 @/ui 导入 Button，尺寸与焦点由共用按钮维护。";

export default [
  {
    files: ["src/pages/**/*.jsx"],
    languageOptions: { parserOptions: { ecmaFeatures: { jsx: true } } },
    rules: {
      "no-restricted-imports": [
        "error",
        {
          paths: [{ name: "@vendor/ui", importNames: ["Button"], message: buttonMessage }],
          patterns: [{ group: ["@vendor/ui/button", "@vendor/ui/button/**"], message: buttonMessage }],
        },
      ],
      "no-restricted-syntax": [
        "error",
        {
          selector: "JSXOpeningElement[name.type='JSXIdentifier'][name.name='button']",
          message: buttonMessage,
        },
        {
          selector: "JSXAttribute[name.name='style']",
          message: "页面请使用组件的排版、间距和密度参数。动态尺寸放在共用组件内处理。",
        },
      ],
    },
  },
];
