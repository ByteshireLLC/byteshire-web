import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { pages } from "./pages";

const fileName = (path: string) => (path === "/" ? "home" : path.replace(/^\/|\/$/g, "").replaceAll("/", "-"));

// Lazy images load only once they are near the screen, so scroll through first.
async function loadEverything(page: Page) {
  await page.evaluate(async () => {
    for (let y = 0; y < document.body.scrollHeight; y += window.innerHeight / 2) {
      window.scrollTo(0, y);
      await new Promise((done) => setTimeout(done, 30));
    }
    window.scrollTo(0, 0);
  });
  await page.waitForFunction(() => [...document.images].every((image) => image.complete));
  await page.evaluate(() => document.fonts.ready);
}

// Text closer than this to either side of the screen looks cut off.
const EDGE = 12;

const textAtTheEdge = (page: Page) =>
  page.evaluate((edge) => {
    const found = new Set<string>();
    const walker = document.createTreeWalker(document.querySelector("body")!, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const text = walker.currentNode.textContent!.trim();
      const parent = walker.currentNode.parentElement!;
      if (!text || parent.closest("script, style, .skip-link") || !parent.checkVisibility()) continue;
      const range = document.createRange();
      range.selectNodeContents(walker.currentNode);
      for (const box of range.getClientRects()) {
        if (box.width && (box.left < edge || box.right > document.documentElement.clientWidth - edge)) found.add(text.slice(0, 60));
      }
    }
    return [...found];
  }, EDGE);

for (const path of pages) {
  test.describe(path, () => {
    // With reduced motion a page rests in its final state, so a full-page
    // screenshot and the contrast checks see all of its content.
    test("looks right and is accessible", async ({ page }, info) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      const response = await page.goto(path);
      expect(response?.status()).toBe(200);
      await loadEverything(page);
      await page.screenshot({ path: `look/${fileName(path)}.${info.project.name}.png`, fullPage: true });

      const broken = await page.evaluate(() => [...document.images].filter((i) => !i.naturalWidth).map((i) => i.src));
      expect.soft(broken, "images that failed to load").toEqual([]);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect.soft(overflow, "pixels the page scrolls sideways").toBe(0);
      expect.soft(await textAtTheEdge(page), `text within ${EDGE} pixels of the screen's edge`).toEqual([]);
      const titleShows = await page.locator("h1").evaluate((h1) => h1.checkVisibility({ opacityProperty: true }));
      expect.soft(titleShows, "the page's title is visible").toBe(true);

      // WCAG A and AA, plus axe's own rules for headings, landmarks and the like.
      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"])
        .analyze();
      const problems = violations.flatMap((v) => v.nodes.map((n) => `${v.id}: ${n.target.join(" ")} — ${n.failureSummary}`));
      expect(problems, "accessibility problems").toEqual([]);
    });
  });
}

// What most visitors see: the jewel cases spreading out as the page scrolls.
test("Discboard's spread in motion", async ({ page }, info) => {
  await page.goto("/discboard/");
  await page.waitForFunction(() => [...document.images].filter((i) => i.loading === "eager").every((i) => i.complete));
  for (const percent of [0, 50, 100]) {
    await page.evaluate((p) => {
      const spread = document.querySelector<HTMLElement>("[data-spread]")!;
      window.scrollTo(0, spread.offsetTop + ((spread.offsetHeight - window.innerHeight) * p) / 100);
    }, percent);
    const progress = () => page.locator(".stage").evaluate((stage) => Number(getComputedStyle(stage).getPropertyValue("--p")));
    await expect.poll(progress).toBeCloseTo(percent / 100, 1);
    await page.screenshot({ path: `look/discboard-spread-${percent}.${info.project.name}.png` });
  }
});

test("Discboard's jewel case turns around when tapped", async ({ page }, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/discboard/");
  const flip = page.getByRole("button", { name: /jewel case/ });
  await flip.click();
  await expect(flip).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".jewel-inner")).not.toHaveCSS("transform", "none");
  const cutOff = await page.locator(".jewel-back").evaluate((back) => back.scrollHeight - back.clientHeight);
  expect.soft(cutOff, "pixels of the track list cut off").toBe(0);
  await page.locator(".jewel").screenshot({ path: `look/discboard-jewel.${info.project.name}.png` });
});
