#!/usr/bin/env node
// Lighthouse limits for the home page and each landing page, on a simulated
// phone. Reads the built site in dist/. Run through `npm run look`.
//
// A page that misses a limit is measured twice more and judged on the median,
// because a busy Mac can slow one run.
import { spawn } from "node:child_process";
import { chromium } from "@playwright/test";
import { launch } from "chrome-launcher";
import lighthouse from "lighthouse";

const PORT = 4398;
const PAGES = ["/", "/discboard/", "/luxfidelium/", "/cirth/", "/gravitas/"];
const LIMITS = {
  "performance score": { read: (r) => r.categories.performance.score * 100, min: 90 },
  "accessibility score": { read: (r) => r.categories.accessibility.score * 100, min: 100 },
  "largest paint (s)": { read: (r) => r.audits["largest-contentful-paint"].numericValue / 1000, max: 2.5 },
  "layout shift": { read: (r) => r.audits["cumulative-layout-shift"].numericValue, max: 0.1 },
  "page weight (KB)": { read: (r) => r.audits["total-byte-weight"].numericValue / 1024, max: 1500 },
};

const misses = (value, { min = -Infinity, max = Infinity }) => value < min || value > max;
const median = (values) => values.toSorted((a, b) => a - b)[Math.floor(values.length / 2)];

// Starting takes a second on a quiet Mac, and over 20 while other apps build.
async function waitForServer(url) {
  const giveUp = Date.now() + 120_000;
  while (Date.now() < giveUp && server.exitCode === null) {
    try {
      if ((await fetch(url)).ok) return;
    } catch {}
    await new Promise((done) => setTimeout(done, 200));
  }
  throw new Error(`the preview server never answered at ${url}. It printed:\n${serverOutput}`);
}

async function measure(url, port) {
  const result = await lighthouse(url, { port, onlyCategories: ["performance", "accessibility"], logLevel: "error" });
  if (result.lhr.runtimeError) throw new Error(`${url}: ${result.lhr.runtimeError.message}`);
  return Object.fromEntries(Object.entries(LIMITS).map(([name, limit]) => [name, limit.read(result.lhr)]));
}

// --ignore-lock keeps the server in the foreground: see playwright.config.ts.
const server = spawn("node_modules/.bin/astro", ["preview", "--port", String(PORT), "--ignore-lock"], { stdio: ["ignore", "pipe", "pipe"] });
let serverOutput = "";
for (const stream of [server.stdout, server.stderr]) stream.on("data", (text) => (serverOutput += text));
let chrome;
let failed = false;
try {
  await waitForServer(`http://localhost:${PORT}/`);
  chrome = await launch({ chromePath: chromium.executablePath(), chromeFlags: ["--headless=new"] });
  for (const path of PAGES) {
    const url = `http://localhost:${PORT}${path}`;
    const runs = [await measure(url, chrome.port)];
    if (Object.entries(LIMITS).some(([name, limit]) => misses(runs[0][name], limit))) {
      runs.push(await measure(url, chrome.port), await measure(url, chrome.port));
    }
    console.log(`${path}${runs.length > 1 ? "  (median of 3)" : ""}`);
    for (const [name, limit] of Object.entries(LIMITS)) {
      const value = median(runs.map((run) => run[name]));
      const missed = misses(value, limit);
      failed ||= missed;
      const bound = limit.min !== undefined ? `at least ${limit.min}` : `at most ${limit.max}`;
      console.log(`  ${missed ? "✗" : "✓"} ${name}: ${Number(value.toFixed(2))} (${bound})`);
    }
  }
} finally {
  await chrome?.kill();
  server.kill();
}
process.exit(failed ? 1 : 0);
