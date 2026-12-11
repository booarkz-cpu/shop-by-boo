import { mkdir } from "node:fs/promises";
import { dirname, join } from "node:path";
import type { Locator, Page } from "@playwright/test";

export async function captureDocumentation(page: Page, name: string, region?: Locator) {
  const directory = process.env.DOCUMENTATION_SCREENSHOTS;
  if (!directory) return;
  const path = join(directory, name);
  await mkdir(dirname(path), { recursive: true });
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  await (region ?? page).screenshot({ path, animations: "disabled" });
}
