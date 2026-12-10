import { mkdir } from "node:fs/promises";
import { dirname, join } from "node:path";
import type { Page } from "@playwright/test";

export async function captureDocumentation(page: Page, name: string) {
  const directory = process.env.DOCUMENTATION_SCREENSHOTS;
  if (!directory) return;
  const path = join(directory, name);
  await mkdir(dirname(path), { recursive: true });
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  await page.screenshot({ path, animations: "disabled" });
}
