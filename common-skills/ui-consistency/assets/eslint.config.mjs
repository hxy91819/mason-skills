// 适用于已有共用按钮、且页面通过组件参数表达样式的项目。
export default [
  {
    files: ["src/pages/**/*.jsx"],
    languageOptions: { parserOptions: { ecmaFeatures: { jsx: true } } },
    rules: {
      "no-restricted-syntax": [
        "error",
        {
          selector: "JSXOpeningElement[name.type='JSXIdentifier'][name.name='button']",
          message: "页面请使用共用 Button，尺寸与焦点由组件维护。",
        },
        {
          selector: "JSXAttribute[name.name='style']",
          message: "页面请使用组件的排版、间距和密度参数。动态尺寸放在共用组件内处理。",
        },
      ],
    },
  },
];
