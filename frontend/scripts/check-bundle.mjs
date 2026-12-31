// Measure gzipped initial JS chunk sizes for landing & learn routes (budget: < 150 KB gzipped)
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const LIMIT_KB = 150;
const nextDir = path.resolve(process.cwd(), ".next");
const manifestPath = path.join(nextDir, "build-manifest.json");

if (!fs.existsSync(manifestPath)) {
  console.error("Missing .next/build-manifest.json. Run `npm run build` first.");
  process.exit(1);
}

const appManifestPath = path.join(nextDir, "app-build-manifest.json");
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const appManifest = fs.existsSync(appManifestPath)
  ? JSON.parse(fs.readFileSync(appManifestPath, "utf8"))
  : { pages: {} };

function gzipSizeKb(relFile) {
  const full = path.join(nextDir, relFile);
  if (!fs.existsSync(full)) return 0;
  const raw = fs.readFileSync(full);
  return zlib.gzipSync(raw).length / 1024;
}

const sharedFiles = new Set([
  ...(manifest.polyfillFiles || []),
  ...(manifest.rootMainFiles || []),
]);

const routesToCheck = [
  "/[locale]/page",
  "/[locale]/learn/page",
];

let failed = false;
console.log(`Bundle Budget Check (max ${LIMIT_KB} KB gzipped initial JS):`);
for (const route of routesToCheck) {
  const files = new Set([...sharedFiles, ...(appManifest.pages?.[route] || [])]);
  const jsFiles = [...files].filter((f) => f.endsWith(".js"));
  let totalKb = 0;
  for (const f of jsFiles) totalKb += gzipSizeKb(f);
  const status = totalKb <= LIMIT_KB ? "PASS" : "WARN";
  if (totalKb > LIMIT_KB) failed = true;
  console.log(`  [${status}] ${route}: ${totalKb.toFixed(1)} KB gzipped (${jsFiles.length} JS chunks)`);
}

if (failed) {
  console.error(`One or more routes exceeded ${LIMIT_KB} KB gzipped budget.`);
  process.exit(1);
}
