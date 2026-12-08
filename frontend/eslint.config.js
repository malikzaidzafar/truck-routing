import js from "@eslint/js";
import jsxA11y from "eslint-plugin-jsx-a11y";
import reactHooks from "eslint-plugin-react-hooks";
import simpleImportSort from "eslint-plugin-simple-import-sort";
import globals from "globals";
import tseslint from "typescript-eslint";

const countedLines = { skipBlankLines: true, skipComments: true };

export default tseslint.config(
  { ignores: ["dist", "src/api/schema.d.ts"] },
  js.configs.recommended,
  ...tseslint.configs.strict,
  reactHooks.configs.flat.recommended,
  jsxA11y.flatConfigs.recommended,
  {
    languageOptions: { globals: globals.browser },
    plugins: { "simple-import-sort": simpleImportSort },
    rules: {
      "simple-import-sort/imports": "error",
      "simple-import-sort/exports": "error",
      "@typescript-eslint/no-explicit-any": "error",
      "@typescript-eslint/ban-ts-comment": "error",
    },
  },
  // ARCHITECTURE.md §4.1: components ≤ 100 lines, other modules ≤ 150.
  { files: ["**/*.ts"], rules: { "max-lines": ["error", { max: 150, ...countedLines }] } },
  { files: ["**/*.tsx"], rules: { "max-lines": ["error", { max: 100, ...countedLines }] } },
  // Only api/hooks may talk to the API client.
  {
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/api/**"],
    rules: {
      "no-restricted-imports": [
        "error",
        {
          patterns: [{ group: ["**/api/client"], message: "Use a hook from api/hooks instead." }],
        },
      ],
    },
  },
);
