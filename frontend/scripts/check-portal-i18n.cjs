// Fails when portal copy that reaches portalText has no German entry.
// Run with: npm run i18n:check
const path = require("path"),
  fs = require("fs");
const root = path.resolve(__dirname, "..");
const ts = require(path.join(root, "node_modules/typescript"));
const PORTAL = [
  "app/dashboard",
  "app/admin",
  "components/nodes",
  "components/admin",
  "components/portal-shell.tsx",
  "components/portal-ui.tsx",
  "components/command-center.tsx",
  "components/usage-chart.tsx",
  "components/invoice-details.tsx",
  "components/confirm-dialog.tsx",
  "components/ai-models.tsx",
  "components/ai-data-processing.tsx",
];
const walkFiles = (p) =>
  fs.statSync(p).isDirectory()
    ? fs.readdirSync(p).flatMap((n) => walkFiles(path.join(p, n)))
    : /\.tsx?$/.test(p)
      ? [p]
      : [];
const files = PORTAL.flatMap((p) => walkFiles(path.join(root, p)));
// Technical terms, units and brand parts that read the same in German.
const SAME_IN_GERMAN = new Set([
  "GPU",
  "GPU ·",
  "CPU",
  "CPU ·",
  "Status",
  "Details",
  "Monitoring",
  "Provider",
  "Region",
  "Region:",
  "Administrator",
  "Name:",
  "Support",
  "Hardware",
  "Audit",
  "Nodes",
  "← Nodes",
  "EUR",
  "GB",
  "GB VRAM",
  "GB VRAM ·",
  "GB RAM ·",
  "VRAM (GB)",
  "RAM (GB)",
  "· RAM",
  "· TX",
  "API:",
  "· API:",
  "RPM ·",
  "TPM · $",
  "vLLM:",
  "· DCGM:",
  "Docker:",
  "Toolkit:",
  "· LiteLLM:",
  "Revision:",
  "· Zone:",
  "RHEIN",
  "COMPUTE",
  "CONTROL PLANE / MONITORING",
  "CONTROL PLANE / SUPPORT",
  "CONTROL PLANE / COMPUTE",
  "Compute",
  "Snapshot",
  "Snapshots",
  "Name",
  "System",
  "Software",
  "CSV",
  "Chat",
  "Embeddings",
  "Streaming",
  "Limits",
]);
const TRANSLATING = {
  PortalHeading: ["kicker", "title", "description"],
  Metric: ["label"],
  Empty: ["text"],
  Status: ["value"],
  DataPanel: ["title", "empty"],
  ConfirmDialog: ["title", "description"],
  RecordForm: ["title", "description"],
  ResourceTable: ["title", "empty"],
};
const keys = new Map();
const jsxNormalize = (s) =>
  s
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)
    .join(" ");
const add = (k, where) => {
  k = k.trim();
  if (/[A-Za-z]{2,}/.test(k) && !keys.has(k)) keys.set(k, where);
};
function literals(node, cb) {
  if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) cb(node.text);
  else if (ts.isParenthesizedExpression(node)) literals(node.expression, cb);
  else if (ts.isConditionalExpression(node)) {
    literals(node.whenTrue, cb);
    literals(node.whenFalse, cb);
  } else if (ts.isBinaryExpression(node) && ["||", "??"].includes(node.operatorToken.getText())) {
    literals(node.left, cb);
    literals(node.right, cb);
  }
}
for (const file of files) {
  const src = ts.createSourceFile(
    file,
    fs.readFileSync(file, "utf8"),
    ts.ScriptTarget.Latest,
    true,
    ts.ScriptKind.TSX,
  );
  const w = (n) => `${file}:${src.getLineAndCharacterOfPosition(n.getStart()).line + 1}`;
  const walk = (node) => {
    if (ts.isJsxElement(node) && node.openingElement.tagName.getText() === "Tr") {
      for (const c of node.children) {
        if (ts.isJsxText(c)) add(jsxNormalize(c.getText()), w(c));
        else if (ts.isJsxExpression(c) && c.expression) literals(c.expression, (k) => add(k, w(c)));
      }
    } else if (ts.isCallExpression(node)) {
      const name = node.expression.getText();
      if (name === "tr" && node.arguments[0]) literals(node.arguments[0], (k) => add(k, w(node)));
      if (name === "portalText" && node.arguments[1]) literals(node.arguments[1], (k) => add(k, w(node)));
    } else if (ts.isJsxAttribute(node) && node.initializer) {
      const tag = node.parent.parent.tagName.getText();
      if ((TRANSLATING[tag] || []).includes(node.name.getText())) {
        const init = ts.isJsxExpression(node.initializer) ? node.initializer.expression : node.initializer;
        if (init) literals(init, (k) => add(k, w(node)));
      }
    } else if (
      ts.isPropertyAssignment(node) &&
      ["label", "title", "description", "header"].includes(node.name.getText())
    ) {
      literals(node.initializer, (k) => add(k, w(node)));
    } else if (
      ts.isParameter(node) &&
      node.initializer &&
      ["description", "title", "empty"].includes(node.name.getText())
    ) {
      literals(node.initializer, (k) => add(k, w(node)));
    } else if (ts.isArrayLiteralExpression(node)) {
      const els = node.elements;
      if (
        els.length >= 2 &&
        ts.isStringLiteral(els[0]) &&
        els[0].text.startsWith("/") &&
        ts.isStringLiteral(els[1])
      )
        add(els[1].text, w(node));
      // Navigation groups: [label, [links…]].
      if (els.length === 2 && ts.isStringLiteral(els[0]) && ts.isArrayLiteralExpression(els[1]))
        add(els[0].text, w(node));
      if (ts.isVariableDeclaration(node.parent) && node.parent.name.getText() === "tabs")
        els.forEach((e) => ts.isStringLiteral(e) && add(e.text, w(e)));
    }
    ts.forEachChild(node, walk);
  };
  walk(src);
}
// Ask the real dictionary: a key is present when portalText changes it.
const Module = require("module");
function load(file) {
  const out = ts.transpileModule(fs.readFileSync(file, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.CommonJS },
  }).outputText;
  const m = new Module(file);
  m.require = (id) => (id.startsWith("@/") ? load(path.join(root, id.slice(2) + ".ts")) : require(id));
  m._compile(out, file);
  return m.exports;
}
const mod = { exports: load(path.join(root, "lib/portal-translations.ts")) };
const translate = (k) => mod.exports.portalText("de", k);
const existing = { has: (k) => translate(k) !== k };
// The same English key in two area dictionaries makes the result depend on merge order.
const owners = {};
for (const file of fs.readdirSync(path.join(root, "lib/translations/de"))) {
  for (const key of Object.keys(Object.values(load(path.join(root, "lib/translations/de", file)))[0])) {
    (owners[key] ||= []).push(file);
  }
}
const duplicates = Object.entries(owners).filter(([, files]) => files.length > 1);
for (const [key, files] of duplicates) console.log(`duplicate key\t${key}\t${files.join(", ")}`);
const missing = [...keys].filter(([k]) => !existing.has(k) && !SAME_IN_GERMAN.has(k) && !/[äöüß]/.test(k));
for (const [k, where] of missing) console.log(`${path.relative(root, where)}\t${k}`);
console.log(`Portal i18n: ${keys.size} source strings, ${missing.length} without German.`);
process.exit(missing.length || duplicates.length ? 1 : 0);
