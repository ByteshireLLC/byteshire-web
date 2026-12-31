---
name: byteshire-site
description: Look after byteshire.com, the Astro site in this repo - refresh an app's version, What's New, listing copy and art with scripts/import-app.py; design or change a landing page, the home page or shared styles; add an app; edit a privacy or terms page; check pages with npm run look; publish and confirm it went live. TRIGGER on "update the site", "the site shows an old version", "import the app", an app that has just gone live on the App Store, "add a landing page", "add an app to the site", "change the privacy policy" or terms page, a campaign short link, a failed npm run build, npm run look or deploy, or /byteshire-site. SKIP writing App Store copy or the legal templates themselves (marketing-documentation), changing App Store Connect (appstore), cutting an app release (release-bs), and publishing a promo board (discboard-boards).
---

# byteshire.com

`SPEC.md` says who the site is for and the principles every page follows. `README.md` says how it is put together and lists every command. Read both before changing a page; this skill says which steps go together, and in what order.

## After an App Goes Live on the App Store

The Support and What's New pages show the version from the last import, so they go out of date with each release until someone imports again.

1. `scripts/import-app.py <slug>` for each app in `scripts/app-sources.json`. It reads the app's own repos and changes nothing there.
2. Read `git diff`. `liveVersion` matches the App Store, no earlier version disappeared, and the new listing copy describes only what has shipped. Copy that is wrong is fixed in the app's `MARKETING.md` and imported again, never here.
3. An `icon.jpg` that changed with no new icon is re-compression noise. Restore it.
4. Check and publish, as below.

## Changing or Adding a Page

- **A landing page is its own design.** Never start from another app's page. The SPEC's principles decide what it may do: no imitation of the app's interface, sacred things never used as decoration, and the app shown only in real captures.
- **To add an app's landing page:** give `src/content/apps/<slug>.yaml` its `brand`, `summary` and `appStore`; add the app to `scripts/app-sources.json` and import it; build `src/pages/<slug>/index.astro`; give it a line and a capture in `src/lib/homeapps.ts` and a branch in `src/components/HomeTree.astro`; then set `landingPage: true`, which adds the header and footer links, Support and What's New. The build fails while the home page lacks an app that has a landing page.
- **Then list its new paths** in `tests/url-contract.txt`, and its pages in `tests/look/pages.ts` and `tests/look/lighthouse.mjs`.
- **A design choice is the user's.** Show rendered options and ask, per the cosmetic-options rule.

### Apple's Marketing Rules

- The App Store badge is Apple's own artwork, unmodified, at least 40 px tall, with clear space around it.
- The app appears in Apple's device bezels through `src/components/Device.astro`: never tilted, shadowed, reflected or covered by copy. A Mac window is shown without one, since no MacBook frame matches its shape.
- Captures show the app as it really runs, with fictional data and no real, copyrighted album art.
- Every store link goes through `src/lib/appstore.ts`, so it carries its campaign token.

## Legal Pages

They live in `src/content/legal/<slug>-<kind>.md`, and marketing-documentation holds the templates. App Store listings and in-app paywalls link to them, so a path in `tests/url-contract.txt` is never renamed or removed. Change `updated` whenever the meaning changes.

## Checking and Publishing

1. `npm run look` through the build queue. It builds the site, checks the URLs, takes the screenshots and runs the accessibility and Lighthouse checks.
2. **Look at the screenshots in `look/`,** at both widths and in light and dark. The automated checks can't see a page that is ugly, crowded or missing something.
3. A push to `main` publishes, so it needs the user's word. Afterwards, confirm the GitHub run succeeded and the live page shows the change.

## Traps

- **`astro preview` and `astro dev` run in the background when Claude starts them,** and a second one is refused while the first is up. Pass `--ignore-lock` for one that ends with its command, or run `npx astro preview stop`.
- **Playwright's browser is tied to its version.** After updating `@playwright/test`, run `npx playwright install chromium`.
- **A class that sets `padding` on an element that also has `wrap`** removes the side margin on phones. Use `padding-block`.

## Rule Visibility

Once per piece of site work: `🏰 byteshire-site: [what changed, and what was checked]`, e.g. `🏰 byteshire-site: Imported Discboard 2.3.1; look passed on 11 pages`
