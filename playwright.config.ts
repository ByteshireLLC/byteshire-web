// The page checks behind `npm run look`: every kind of page, at phone and
// desktop widths, in light and dark (SPEC › Principles › "Claude looks before
// calling it done"). They read the built site in dist/ and run on this Mac only.
import { defineConfig } from "@playwright/test";

const PORT = 4399;
const phone = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
const desktop = { viewport: { width: 1280, height: 800 } };

export default defineConfig({
  testDir: "tests/look",
  outputDir: "look/failures",
  fullyParallel: true,
  // Other projects build on this Mac at the same time, so leave them room.
  workers: 3,
  timeout: 30_000,
  reporter: "list",
  use: { baseURL: `http://localhost:${PORT}`, browserName: "chromium" },
  projects: [
    { name: "phone-light", use: { ...phone, colorScheme: "light" } },
    { name: "phone-dark", use: { ...phone, colorScheme: "dark" } },
    { name: "desktop-light", use: { ...desktop, colorScheme: "light" } },
    { name: "desktop-dark", use: { ...desktop, colorScheme: "dark" } },
  ],
  webServer: {
    // --ignore-lock keeps the server in the foreground, so it stops with the run.
    // Without it, Astro starts a background one whenever a coding agent runs it.
    command: `npx astro preview --port ${PORT} --ignore-lock`,
    url: `http://localhost:${PORT}/`,
    reuseExistingServer: false,
    stdout: "pipe",
    // Starting takes a second on a quiet Mac, and over 30 while other apps build.
    timeout: 120_000,
  },
});
