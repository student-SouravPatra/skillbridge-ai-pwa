// Measure gzipped initial JS chunk sizes for landing & learn routes (budget: < 150 KB gzipped)
// Excludes Next.js `nomodule` legacy polyfill chunk from modern-browser total (printed separately for transparency).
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
  return zlib.gzipSync(fs.readFileSync(full)).length / 1024;
}

const polyfillKb = (manifest.polyfillFiles || [])
  .filter((f) => f.endsWith(".js"))
  .reduce((acc, f) => acc + gzipSizeKb(f), 0);

const sharedModernFiles = new Set([...(manifest.rootMainFiles || [])]);
const routesToCheck = ["/[locale]/page", "/[locale]/learn/page"];

let failed = false;
console.log(`Bundle Budget Check (modern browsers, max ${LIMIT_KB} KB gzipped initial JS):`);
console.log(`  [INFO] legacy nomodule polyfill (not fetched by modern browsers): ${polyfillKb.toFixed(1)} KB gzipped`);

for (const route of routesToCheck) {
  const files = new Set([...sharedModernFiles, ...(appManifest.pages?.[route] || [])]);
  const jsFiles = [...files].filter((f) => f.endsWith(".js"));
  const totalKb = jsFiles.reduce((acc, f) => acc + gzipSizeKb(f), 0);
  const status = totalKb <= LIMIT_KB ? "PASS" : "WARN";
  if (totalKb > LIMIT_KB) failed = true;
  console.log(`  [${status}] ${route}: ${totalKb.toFixed(1)} KB gzipped (${jsFiles.length} JS chunks)`);
}

if (failed) {
  console.error(`One or more routes exceeded ${LIMIT_KB} KB gzipped budget.`);
  process.exit(1);
}
