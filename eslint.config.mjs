export default [{
  files: ["mods/**/*.js", "lib/**/*.js"],
  languageOptions: { ecmaVersion: "latest", sourceType: "module", globals: { localStorage: "readonly", console: "readonly" } },
  rules: { "no-undef": "error", "no-unreachable": "error", "no-duplicate-imports": "error" }
}];
