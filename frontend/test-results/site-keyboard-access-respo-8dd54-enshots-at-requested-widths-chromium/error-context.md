# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: site.spec.ts >> keyboard access, responsive navigation and screenshots at requested widths
- Location: tests\e2e\site.spec.ts:33:1

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByRole('navigation', { name: 'Main navigation' })
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" getByRole('navigation', { name: 'Main navigation' }) with timeout 5000ms
  - waiting for getByRole('navigation', { name: 'Main navigation' })

```

```yaml
- link "Skip to content":
  - /url: "#main"
- banner:
  - link "CareerLens home":
    - /url: /
    - text: CareerLens AI
  - button "Open navigation"
- main:
  - paragraph: Career decisions, with evidence
  - heading "See what you bring. Understand what roles ask for." [level=1]
  - paragraph: CareerLens helps students compare their reported and evidenced skills with role requirements, explore fictional employer feedback and get clear explanations along the way.
  - link "Explore the synthetic demo":
    - /url: /demo
  - link "Sign in to your workspace":
    - /url: /sign-in
  - paragraph: Independent student decision support. Role relevance is not a hiring prediction.
  - heading "A clearer way to explore" [level=2]
  - text: Fictional catalog
  - article:
    - paragraph: 01 · Understand
    - heading "Start with your evidence" [level=3]
    - paragraph: Track confirmed, reported and not-yet-evidenced skills separately.
  - article:
    - paragraph: 02 · Compare
    - heading "Explore role requirements" [level=3]
    - paragraph: See relative relevance with transparent score components and constraints.
  - article:
    - paragraph: 03 · Decide
    - heading "Keep control of your data" [level=3]
    - paragraph: Private workspaces are protected by the API. Demo records are synthetic and read-only.
  - paragraph: Synthetic data notice
  - heading "Examples are clearly labeled." [level=2]
  - paragraph: Companies, profiles, roles and review excerpts in the public demo are fictional dataset records. They do not describe actual employers or students.
  - link "Read privacy and data details":
    - /url: /privacy
  - paragraph: Service status
  - heading "Checking API availability…" [level=2]
  - paragraph: Current public demo catalog counts are loading. These are catalog records, not user activity.
  - link "How the methodology works":
    - /url: /methodology
- contentinfo:
  - link "CareerLens AI":
    - /url: /
  - paragraph: Independent student decision support.
  - link "Privacy":
    - /url: /privacy
  - link "Methodology":
    - /url: /methodology
  - link "Settings":
    - /url: /settings
  - paragraph: Synthetic examples are clearly labeled. Relevance is not a hiring prediction.
```

# Test source

```ts
  1  | import { expect, test } from "@playwright/test";
  2  | import { mkdir } from "node:fs/promises";
  3  | import path from "node:path";
  4  | 
  5  | test("guest can explore synthetic catalog, company evidence and grounded demo chat", async ({ page }) => {
  6  |   await page.setViewportSize({ width: 1440, height: 1000 });
  7  |   await page.goto("/");
  8  |   await expect(page.getByRole("heading", { name: /see what you bring/i })).toBeVisible();
  9  |   await page.getByRole("link", { name: /explore the synthetic demo/i }).click();
  10 |   await expect(page.getByText(/fictional demo data/i)).toBeVisible();
  11 |   await expect(page.getByRole("heading", { name: /example profile/i })).toBeVisible();
  12 |   await page.getByRole("link", { name: "Browse full catalog" }).click();
  13 |   await expect(page.getByRole("heading", { name: "Explore roles" })).toBeVisible();
  14 |   const role = page.locator(".role-card h3 a").first();
  15 |   await expect(role).toBeVisible();
  16 |   await role.click();
  17 |   await expect(page.getByRole("heading", { name: "Role overview" })).toBeVisible();
  18 |   await page.goto("/companies");
  19 |   await expect(page.getByText("Fictional company", { exact: true }).first()).toBeVisible();
  20 |   const company = page.locator(".card h2 a").first();
  21 |   const companyName = await company.innerText();
  22 |   await company.click();
  23 |   await expect(page.getByRole("heading", { name: "Sentiment counts" })).toBeVisible();
  24 |   await expect(page.getByRole("table", { name: "Accessible review distribution counts" })).toBeVisible();
  25 |   await page.goto("/copilot");
  26 |   await page.getByLabel("Your question").fill(`What evidence is available for ${companyName}?`);
  27 |   await page.getByRole("button", { name: "Send" }).click();
  28 |   await expect(page.getByText(/Synthetic evidence|abstained|unavailable/i).last()).toBeVisible({ timeout: 15_000 });
  29 |   await page.goto("/privacy");
  30 |   await expect(page.getByRole("heading", { name: "Privacy and data" })).toBeVisible();
  31 | });
  32 | 
  33 | test("keyboard access, responsive navigation and screenshots at requested widths", async ({ page }) => {
  34 |   const output = path.join(process.cwd(), "test-results", "screenshots");
  35 |   await mkdir(output, { recursive: true });
  36 |   for (const width of [1440, 768, 390]) {
  37 |     await page.setViewportSize({ width, height: 900 });
  38 |     await page.goto("/");
  39 |     await expect(page.getByRole("link", { name: /explore the synthetic demo/i })).toBeVisible();
  40 |     const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  41 |     expect(overflow, `horizontal overflow at ${width}px`).toBe(false);
  42 |     await page.screenshot({ path: path.join(output, `home-${width}.png`), fullPage: true });
  43 |   }
  44 |   await page.setViewportSize({ width: 390, height: 844 });
  45 |   await page.goto("/");
  46 |   const menu = page.getByRole("button", { name: "Open navigation" });
  47 |   await menu.focus(); await page.keyboard.press("Enter");
> 48 |   await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
     |                                                                           ^ Error: expect(locator).toBeVisible() failed
  49 |   await expect(page.getByRole("link", { name: "Explore", exact: true })).toBeFocused();
  50 |   await page.emulateMedia({ reducedMotion: "reduce" });
  51 |   const duration = await page.locator("html").evaluate((el) => getComputedStyle(el).scrollBehavior);
  52 |   expect(duration).toBe("auto");
  53 | });
  54 | 
  55 | test("protected views show backend authorization expiry clearly", async ({ page }) => {
  56 |   await page.goto("/dashboard");
  57 |   await expect(page.getByRole("alert")).toContainText(/session has expired|not signed in/i);
  58 |   await expect(page.getByRole("link", { name: "Go to sign in" })).toBeVisible();
  59 | });
  60 | 
  61 | test("sign-in reflects actual backend identity configuration", async ({ page }) => {
  62 |   await page.goto("/sign-in");
  63 |   const configured = await page.getByRole("button", { name: "Continue to sign in" }).count();
  64 |   if (configured) await expect(page.getByRole("button", { name: "Continue to sign in" })).toBeEnabled();
  65 |   else await expect(page.getByText(/sign-in is not configured/i)).toBeVisible();
  66 | });
  67 | 
```