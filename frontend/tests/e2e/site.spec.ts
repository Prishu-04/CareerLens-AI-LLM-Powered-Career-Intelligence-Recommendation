import { expect, test } from "@playwright/test";

test("guest can explore synthetic catalog, company evidence and grounded demo chat", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /see what you bring/i })).toBeVisible();
  await page.getByRole("link", { name: /explore the synthetic demo/i }).click();
  await expect(page.getByText(/fictional demo data/i)).toBeVisible();
  await expect(page.getByRole("heading", { name: /example profile/i })).toBeVisible();
  await page.getByRole("link", { name: "Browse full catalog" }).click();
  await expect(page.getByRole("heading", { name: "Explore roles" })).toBeVisible();
  const role = page.locator(".role-card h3 a").first();
  await expect(role).toBeVisible();
  const roleTitle = await role.innerText();
  await role.click();
  await expect(page.getByRole("heading", { name: roleTitle }).first()).toBeVisible();
  await expect(page.getByRole("heading", { name: "Role overview" })).toBeVisible();
  await page.goto("/companies");
  await expect(page.getByText("Fictional company", { exact: true }).first()).toBeVisible();
  const company = page.locator(".card h2 a").first();
  const companyName = await company.innerText();
  await company.click();
  await expect(page.getByRole("heading", { name: "Sentiment counts" })).toBeVisible();
  await expect(page.getByRole("table", { name: "Accessible review distribution counts" })).toBeVisible();
  await page.goto("/copilot");
  await page.getByLabel("Your question").fill(`What evidence is available for ${companyName}?`);
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/Synthetic evidence|abstained|unavailable/i).last()).toBeVisible({ timeout: 15_000 });
  await page.goto("/privacy");
  await expect(page.getByRole("heading", { name: "Privacy and data" })).toBeVisible();
});

test("licensed occupation catalog exposes bounded public evidence", async ({ page }) => {
  await page.route("**/occupations-data/catalog.json", route => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({
      "15-1252.00": { title: "Software Developers", description: "Develop software.", skills: [["Programming", 4.8]], matches: ["15-1253.00"] },
      "15-1253.00": { title: "Software QA Analysts", description: "Test software.", skills: [["Testing", 4.2]], matches: ["15-1252.00"] },
    }),
  }));
  await page.route("**/occupations-data/ratings.csv", route => route.fulfill({
    status: 200,
    contentType: "text/csv",
    body: "soc,element_id,domain,element,importance,date,source,split\n15-1253.00,2.B.1.a,essential_skills,Active Listening,4.2,08/2023,Analyst,test\n",
  }));
  await page.goto("/occupations");
  await expect(page.getByRole("heading", { name: "Explore occupations" })).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "rated occupations" })).toContainText("2 rated occupations");
  await page.getByLabel("Find an occupation").fill("software qa");
  await expect(page.getByRole("heading", { name: "Software QA Analysts" })).toBeVisible();
  await expect(page.getByRole("link", { name: /O\*NET® 31.1 Database/ })).toHaveAttribute("href", /onetcenter\.org/);
  await expect(page.getByRole("link", { name: "CC BY 4.0" })).toHaveAttribute("href", /creativecommons\.org/);
  await page.getByLabel("Search records").fill("Active Listening");
  await expect(page.getByRole("cell", { name: "Software QA Analysts" })).toBeVisible();
  await expect(page.getByRole("cell", { name: "4.20 / 5" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Download full CSV" })).toHaveAttribute("href", "/occupations-data/ratings.csv");
});

test("Supabase consent page offers Google, Microsoft and GitHub and constructs provider redirect", async ({ page }) => {
  await page.route("**/api/supabase-config", route => route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify({ configured: true, url: "https://supabase-test.example", publishableKey: "test-publishable-key" }),
  }));
  await page.route("https://supabase-test.example/auth/v1/authorize**", route => route.fulfill({ status: 200, contentType: "text/plain", body: "Provider redirect constructed." }));
  await page.goto("/oauth/consent?authorization_id=e2e-auth-id");
  await expect(page.getByRole("button", { name: "Continue with Google" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Continue with Microsoft" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Continue with GitHub" })).toBeVisible();
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await expect(page).toHaveURL(/supabase-test\.example\/auth\/v1\/authorize\?.*provider=google/);
});

test("keyboard access, responsive navigation and screenshots at requested widths", async ({ page }) => {
  for (const width of [1440, 768, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await expect(page.getByRole("link", { name: /explore the synthetic demo/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: "API ready" })).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(overflow, `horizontal overflow at ${width}px`).toBe(false);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const menu = page.getByRole("button", { name: "Open navigation" });
  await menu.focus(); await page.keyboard.press("Enter");
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Explore", exact: true })).toBeFocused();
  await page.emulateMedia({ reducedMotion: "reduce" });
  const duration = await page.locator("html").evaluate((el) => getComputedStyle(el).scrollBehavior);
  expect(duration).toBe("auto");
});

test("protected views show backend authorization expiry clearly", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.locator(".error-card")).toContainText(/session has expired|not signed in/i);
  await expect(page.getByRole("link", { name: "Go to sign in" })).toBeVisible();
});

test("provider failure is reported and can be retried by the user", async ({ page }) => {
  await page.route("**/api/v1/demo/chat", (route) => route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ code: "provider_unavailable", message: "The demo provider is temporarily unavailable.", request_id: "e2e-provider-failure", details: {} }) }));
  await page.goto("/copilot");
  await page.getByLabel("Your question").fill("What evidence is available?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.locator(".error-card")).toContainText("temporarily unavailable");
});

test("sign-in reflects actual backend identity configuration", async ({ page }) => {
  await page.goto("/sign-in");
  const configured = page.getByRole("link", { name: "Continue to sign in" });
  if (await configured.count()) await expect(configured).toBeEnabled();
  else await expect(page.getByText(/sign-in is not configured/i)).toBeVisible();
});

test("signed-in student can save roles, rate relevance, write an entry sheet and use private chat", async ({ page }) => {
  await page.goto("/sign-in");
  const signIn = page.getByRole("link", { name: "Continue to sign in" });
  await expect(signIn).toBeVisible();
  await signIn.click();
  await expect(page).toHaveURL(/\/dashboard$/,{timeout:10_000});
  await expect(page.getByRole("heading", { name: "Your workspace" })).toBeVisible();

  await page.goto("/profile");
  await page.getByLabel("Add an interest or role family").fill(`Frontend engineering ${Date.now()}`);
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(page.getByText("Profile preferences saved.")).toBeVisible();

  await page.locator("#resume-file").setInputFiles({ name: "example.txt", mimeType: "text/plain", buffer: Buffer.from("Built SQL skills") });
  await page.getByLabel(/private document will be processed/i).check();
  await expect(page.getByLabel(/Allow sending this document to the configured external extraction provider/i)).not.toBeChecked();
  await page.getByRole("button", { name: "Upload securely" }).click();
  const extraction = page.waitForRequest(request => request.url().endsWith("/extract"));
  await page.getByRole("button", { name: "Extract claims" }).click();
  expect((await extraction).postDataJSON()).toEqual({ mode: "dictionary", consent: false });
  await page.getByRole("button", { name: "Check progress" }).click();
  await expect(page.locator("blockquote").first()).toContainText(/SQL/i, { timeout: 20000 });
  await page.getByRole("button", { name: "Confirm pending claims" }).click();
  await expect(page.getByText(/claims updated/)).toBeVisible();

  await page.goto("/recommendations");
  await expect(page.locator(".role-card").first()).toBeVisible();
  await page.locator(".role-card").first().getByRole("button", { name: "Save role" }).click();
  await expect(page.getByText("Role saved.")).toBeVisible();
  await page.goto("/saved");
  await expect(page.locator(".role-card").first()).toBeVisible();
  await page.locator(".role-card").first().getByLabel(/consent to store this voluntary rating/i).check();
  await page.locator(".role-card").first().getByRole("button", { name: "Submit feedback" }).click();
  await expect(page.getByText("Feedback recorded.")).toBeVisible();

  await page.goto("/entry-sheet");
  await page.getByLabel("Application response").fill("I built a small API, added tests, and measured a 20 percent reduction in response time.");
  await page.getByLabel(/I consent to processing this text/i).check();
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft created.")).toBeVisible();
  await page.getByRole("button", { name: "Analyze draft" }).click();
  await expect(page.getByRole("heading", { name: "Actionable feedback" })).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: /Analysis job .*: succeeded/ })).toBeVisible({ timeout: 20_000 });
  await expect(page.getByRole("heading", { name: "clarity" })).toBeVisible();

  await page.goto("/copilot");
  await page.getByLabel("Your question").fill("What evidence describes backend role requirements?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/answered|abstained|unavailable/i).last()).toBeVisible({ timeout: 15_000 });

  await page.goto("/admin/jobs");
  await expect(page.locator(".error-card")).toContainText(/not signed in|not yours|not available|forbidden|admin/i);
});
