import {expect, type Locator, type Page} from '@playwright/test';

export async function expectScrollToRespectMotionPreference(page: Page, trigger: Locator, target: Locator) {
  await target.evaluate(element => {
    const scroll = element.scrollIntoView.bind(element);
    element.scrollIntoView = options => {
      element.setAttribute('data-test-scroll-behavior', typeof options === 'object' ? options.behavior ?? '' : '');
      scroll(options);
    };
  });

  for (const [reducedMotion, behavior] of [['no-preference', 'smooth'], ['reduce', 'auto']] as const) {
    await page.emulateMedia({reducedMotion});
    await trigger.press('Enter');
    await expect(target).toHaveAttribute('data-test-scroll-behavior', behavior);
    await expect(target).toBeInViewport();
    await expect(trigger).toBeFocused();
  }
}
