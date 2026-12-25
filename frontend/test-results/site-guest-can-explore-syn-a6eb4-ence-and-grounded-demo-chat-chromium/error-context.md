# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: site.spec.ts >> guest can explore synthetic catalog, company evidence and grounded demo chat
- Location: tests\e2e\site.spec.ts:5:1

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByRole('heading', { name: 'Statistics Analytics Associate' })
Expected: visible
Error: strict mode violation: getByRole('heading', { name: 'Statistics Analytics Associate' }) resolved to 4 elements:
    1) <h3>…</h3> aka getByRole('heading', { name: 'Statistics Analytics Associate' }).first()
    2) <h3>…</h3> aka getByRole('heading', { name: 'Statistics Analytics Associate' }).nth(1)
    3) <h3>…</h3> aka getByRole('heading', { name: 'Statistics Analytics Associate' }).nth(2)
    4) <h3>…</h3> aka getByRole('heading', { name: 'Statistics Analytics Associate' }).nth(3)

Call log:
  - Expect "toBeVisible" getByRole('heading', { name: 'Statistics Analytics Associate' }) with timeout 5000ms
  - waiting for getByRole('heading', { name: 'Statistics Analytics Associate' })

```

# Page snapshot

```yaml
- generic [active] [ref=e1]:
  - link "Skip to content" [ref=e2] [cursor=pointer]:
    - /url: "#main"
  - generic [ref=e3]:
    - banner [ref=e4]:
      - link "CareerLens home" [ref=e5] [cursor=pointer]:
        - /url: /
        - generic [aria-hidden] [ref=e6]: C
        - generic [ref=e7]: CareerLens AI
      - navigation "Main navigation" [ref=e8]:
        - link "Explore" [ref=e9] [cursor=pointer]:
          - /url: /demo
        - link "Roles" [ref=e10] [cursor=pointer]:
          - /url: /roles
        - link "Companies" [ref=e11] [cursor=pointer]:
          - /url: /companies
        - link "Methodology" [ref=e12] [cursor=pointer]:
          - /url: /methodology
        - link "Workspace" [ref=e13] [cursor=pointer]:
          - /url: /dashboard
      - link "Sign in" [ref=e15] [cursor=pointer]:
        - /url: /sign-in
    - main [ref=e16]:
      - generic [ref=e18]:
        - paragraph [ref=e19]: CareerLens workspace
        - heading "Statistics Analytics Associate" [level=1] [ref=e20]
      - generic [ref=e21]:
        - generic [ref=e22]:
          - generic [ref=e23]:
            - generic [ref=e24]: Synthetic source
            - generic [ref=e25]: Analytics
          - heading "Role overview" [level=2] [ref=e26]
          - paragraph [ref=e27]: Explore transit delays through Statistics and Excel. Prefer Tableau.
          - paragraph [ref=e28]:
            - text: Source Analytics-role-00 · version synthetic-v1 ·
            - link "View source record" [ref=e29] [cursor=pointer]:
              - /url: synthetic://Analytics-role-00
          - generic [ref=e30]:
            - link "Compare profile skills" [ref=e31] [cursor=pointer]:
              - /url: /skill-gap?role_id=Analytics-role-00
            - button "Save role" [ref=e32] [cursor=pointer]
            - button "Dismiss role" [ref=e33] [cursor=pointer]
          - paragraph [ref=e34]: Dismissal is an explicit choice and affects future personalized recommendations.
        - generic [ref=e35]:
          - paragraph [ref=e36]: Requirement evidence
          - heading "Listed skills" [level=2] [ref=e37]
          - generic [ref=e38]:
            - generic [ref=e39]:
              - generic [ref=e40]:
                - strong [ref=e41]: excel
                - paragraph [ref=e42]: Required · Excel
              - generic [ref=e43]: Analytics-skill-02
            - generic [ref=e44]:
              - generic [ref=e45]:
                - strong [ref=e46]: statistics
                - paragraph [ref=e47]: Required · Statistics
              - generic [ref=e48]: Analytics-skill-03
            - generic [ref=e49]:
              - generic [ref=e50]:
                - strong [ref=e51]: tableau
                - paragraph [ref=e52]: Listed · Tableau
              - generic [ref=e53]: Analytics-skill-01
      - generic [ref=e54]:
        - paragraph [ref=e55]: Optional relevance feedback
        - heading "Was this role useful to explore?" [level=2] [ref=e56]
        - generic [ref=e57]:
          - generic [ref=e58]:
            - generic [ref=e59]: Rating
            - combobox "Rating" [ref=e60]:
              - option "5 of 5" [selected]
              - option "4 of 5"
              - option "3 of 5"
              - option "2 of 5"
              - option "1 of 5"
          - generic [ref=e61]:
            - checkbox "I consent to storing this voluntary rating for product evaluation. It will not automatically retrain a model." [ref=e62]
            - text: I consent to storing this voluntary rating for product evaluation. It will not automatically retrain a model.
          - button "Send feedback" [disabled] [ref=e63]
    - contentinfo [ref=e64]:
      - generic [ref=e65]:
        - link "CareerLens AI" [ref=e66] [cursor=pointer]:
          - /url: /
          - text: CareerLens
          - generic [ref=e67]: AI
        - paragraph [ref=e68]: Independent student decision support.
      - generic [ref=e69]:
        - link "Privacy" [ref=e70] [cursor=pointer]:
          - /url: /privacy
        - link "Methodology" [ref=e71] [cursor=pointer]:
          - /url: /methodology
        - link "Settings" [ref=e72] [cursor=pointer]:
          - /url: /settings
      - paragraph [ref=e73]: Synthetic examples are clearly labeled. Relevance is not a hiring prediction.
  - generic [ref=e76]:
    - generic [ref=e77]: Drag to move the badge to another corner. To move it with a keyboard, open Preferences and choose Position.
    - button "Open Next.js Dev Tools" [ref=e80]
  - alert [ref=e84]: Explore roles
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
  16 |   const roleTitle = await role.innerText();
  17 |   await role.click();
> 18 |   await expect(page.getByRole("heading", { name: roleTitle })).toBeVisible();
     |                                                                ^ Error: expect(locator).toBeVisible() failed
  19 |   await expect(page.getByRole("heading", { name: "Role overview" })).toBeVisible();
  20 |   await page.goto("/companies");
  21 |   await expect(page.getByText("Fictional company", { exact: true }).first()).toBeVisible();
  22 |   const company = page.locator(".card h2 a").first();
  23 |   const companyName = await company.innerText();
  24 |   await company.click();
  25 |   await expect(page.getByRole("heading", { name: "Sentiment counts" })).toBeVisible();
  26 |   await expect(page.getByRole("table", { name: "Accessible review distribution counts" })).toBeVisible();
  27 |   await page.goto("/copilot");
  28 |   await page.getByLabel("Your question").fill(`What evidence is available for ${companyName}?`);
  29 |   await page.getByRole("button", { name: "Send" }).click();
  30 |   await expect(page.getByText(/Synthetic evidence|abstained|unavailable/i).last()).toBeVisible({ timeout: 15_000 });
  31 |   await page.goto("/privacy");
  32 |   await expect(page.getByRole("heading", { name: "Privacy and data" })).toBeVisible();
  33 | });
  34 | 
  35 | test("keyboard access, responsive navigation and screenshots at requested widths", async ({ page }) => {
  36 |   const output = path.join(process.cwd(), "test-results", "screenshots");
  37 |   await mkdir(output, { recursive: true });
  38 |   for (const width of [1440, 768, 390]) {
  39 |     await page.setViewportSize({ width, height: 900 });
  40 |     await page.goto("/");
  41 |     await expect(page.getByRole("link", { name: /explore the synthetic demo/i })).toBeVisible();
  42 |     const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  43 |     expect(overflow, `horizontal overflow at ${width}px`).toBe(false);
  44 |     await page.screenshot({ path: path.join(output, `home-${width}.png`), fullPage: true });
  45 |   }
  46 |   await page.setViewportSize({ width: 390, height: 844 });
  47 |   await page.goto("/");
  48 |   const menu = page.getByRole("button", { name: "Open navigation" });
  49 |   await menu.focus(); await page.keyboard.press("Enter");
  50 |   await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  51 |   await expect(page.getByRole("link", { name: "Explore", exact: true })).toBeFocused();
  52 |   await page.emulateMedia({ reducedMotion: "reduce" });
  53 |   const duration = await page.locator("html").evaluate((el) => getComputedStyle(el).scrollBehavior);
  54 |   expect(duration).toBe("auto");
  55 | });
  56 | 
  57 | test("protected views show backend authorization expiry clearly", async ({ page }) => {
  58 |   await page.goto("/dashboard");
  59 |   await expect(page.locator(".error-card")).toContainText(/session has expired|not signed in/i);
  60 |   await expect(page.getByRole("link", { name: "Go to sign in" })).toBeVisible();
  61 | });
  62 | 
  63 | test("sign-in reflects actual backend identity configuration", async ({ page }) => {
  64 |   await page.goto("/sign-in");
  65 |   const configured = await page.getByRole("button", { name: "Continue to sign in" }).count();
  66 |   if (configured) await expect(page.getByRole("button", { name: "Continue to sign in" })).toBeEnabled();
  67 |   else await expect(page.getByText(/sign-in is not configured/i)).toBeVisible();
  68 | });
  69 | 
```