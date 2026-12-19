import vue from "eslint-plugin-vue";

export default [
  ...vue.configs["flat/essential"],
  { rules: { "no-debugger": "error", "no-unreachable": "error" } }
];
