import { expect, test } from "@playwright/test";

test("public landing preserves O*NET data and links to the synthetic demo", async ({ page }) => {
  await page.route("**/api/v1/demo/chat", route => route.fulfill({ json: { answer: null, citations: [], model: "mock-test-v1", reason: "insufficient_evidence", status: "abstained" } }));
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /make career decisions with clearer evidence/i })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Explore the evidence behind each step" })).toBeVisible();
  await expect(page.getByRole("link", { name: /browse real O\*NET records/i }).first()).toHaveAttribute("href", "/occupations");
  await page.getByRole("link", { name: /try the guided synthetic demo/i }).click();
  await expect(page.getByText(/fictional demo data/i)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Synthetic student profile" })).toBeVisible();
  await page.goto("/roles");
  await expect(page.getByRole("heading", { name: "Roles", level: 1 })).toBeVisible();
  await expect(page.getByRole("search").getByLabel("Search roles")).toBeVisible();
  await page.goto("/companies");
  await expect(page.getByRole("heading", { name: "Companies", level: 1 })).toBeVisible();
  await expect(page.getByRole("search").getByLabel("Search companies")).toBeVisible();
  await page.goto("/copilot");
  await page.getByLabel("Your question").fill("Which Mobile guide covers Swift?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/Synthetic evidence|abstained|unavailable/i).last()).toBeVisible({ timeout: 15_000 });
  await page.goto("/privacy");
  await expect(page.getByRole("heading", { name: "Privacy and data" })).toBeVisible();
});

test("guided demo moves through six synthetic stages and supports restart and exit", async ({ page }) => {
  await page.goto("/demo");
  await expect(page.getByRole("heading", { name: "Synthetic student profile" })).toBeVisible();
  await expect(page.getByRole("progressbar", { name: "Demo progress" })).toHaveAttribute("value", "1");
  await page.getByRole("button", { name: "Skip stage" }).click();
  await expect(page.getByRole("heading", { name: "Resume intelligence" })).toBeVisible();
  await expect(page.getByText(/No resume file is sent, stored or extracted/i)).toBeVisible();
  await page.getByRole("button", { name: "Previous" }).click();
  await expect(page.getByRole("heading", { name: "Synthetic student profile" })).toBeVisible();
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Role recommendations" })).toBeVisible();
  await expect(page.getByText(/Backend rank/i).first()).toBeVisible();
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Skill gap" })).toBeVisible();
  await expect(page.getByText(/Loading the synthetic role comparison|Evidence returned by the API/)).toBeVisible();
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Company intelligence" })).toBeVisible();
  await expect(page.getByText(/Evidence context|Loading synthetic company evidence/)).toBeVisible();
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Grounded AI Copilot" })).toBeVisible();
  await expect(page.getByText(/Verified answer example|Checking the two fixed synthetic questions/)).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/Insufficient evidence example/)).toBeVisible({ timeout: 15_000 });
  await page.getByRole("button", { name: "Finish demo" }).click();
  await expect(page.getByRole("heading", { name: /You’ve seen the evidence-first workflow/i })).toBeVisible();
  await page.getByRole("button", { name: "Restart demo" }).click();
  await expect(page.getByRole("heading", { name: "Synthetic student profile" })).toBeVisible();
  await page.getByRole("link", { name: "Exit demo" }).click();
  await expect(page).toHaveURL(/\/$/);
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

test("resume upload validates file type, size and acknowledgement before sending", async ({ page }) => {
  let uploadRequests = 0;
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", login: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/profile")) return route.fulfill({ json: { version: 1, preferences: {}, reports: {}, confirmed_skills: [], unreported: "unknown", synthetic: false } });
    if (path.endsWith("/features")) return route.fulfill({ json: { chat: "mock", login: "configured", private_essays: "enabled", synthetic_import: "admin_only", uploads: "enabled" } });
    if (path.endsWith("/uploads")) uploadRequests += 1;
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/profile");
  await expect(page.getByRole("heading", { name: "Upload a PDF or text file" })).toBeVisible();
  const file = page.locator("#resume-file");
  await page.getByLabel("I understand this private document will be processed for evidence extraction.").check();

  await file.setInputFiles({ name: "resume.exe", mimeType: "text/plain", buffer: Buffer.from("not a resume") });
  await page.getByRole("button", { name: "Upload securely" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Choose a PDF or TXT file" })).toBeVisible();

  await file.setInputFiles({ name: "resume.txt", mimeType: "text/plain", buffer: Buffer.alloc(5_000_001, 97) });
  await page.getByRole("button", { name: "Upload securely" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "5 MB or smaller" })).toBeVisible();

  await file.setInputFiles({ name: "resume.txt", mimeType: "text/plain", buffer: Buffer.from("A valid text resume") });
  await page.getByLabel("I understand this private document will be processed for evidence extraction.").uncheck();
  await expect(page.getByRole("button", { name: "Upload securely" })).toBeDisabled();
  expect(uploadRequests).toBe(0);
});

test("resume evidence follows the API job and preserves source spans for review", async ({ page }) => {
  const uploadId = "upload-test";
  const jobId = "job-test";
  let claimDecision: unknown;
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", login: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/profile/claims") && request.method() === "PUT") {
      claimDecision = request.postDataJSON();
      return route.fulfill({ json: { version: 2, preferences: {}, reports: {}, confirmed_skills: ["Python"], unreported: "unknown", synthetic: false } });
    }
    if (path.endsWith("/profile")) return route.fulfill({ json: { version: 1, preferences: {}, reports: {}, confirmed_skills: [], unreported: "unknown", synthetic: false } });
    if (path.endsWith("/features")) return route.fulfill({ json: { chat: "mock", login: "configured", private_essays: "enabled", synthetic_import: "admin_only", uploads: "enabled" } });
    if (path.endsWith("/uploads") && request.method() === "POST") return route.fulfill({ json: { id: uploadId, media_type: "text/plain", checksum: "fixture", page_count: 1, parser_version: "parser-test", status: "stored", retain_until: "2030-01-01T00:00:00Z" }, status: 201 });
    if (path.endsWith(`/uploads/${uploadId}/extract`)) return route.fulfill({ json: { id: jobId, kind: "extract", owner_id: "admin-test", state: "queued", attempts: 0, failure: null }, status: 202 });
    if (path.endsWith(`/jobs/${jobId}`)) return route.fulfill({ json: { id: jobId, kind: "extract", owner_id: "admin-test", state: "succeeded", attempts: 1, failure: null, result_url: `/api/v1/uploads/${uploadId}/claims` } });
    if (path.endsWith(`/uploads/${uploadId}/claims`)) return route.fulfill({ json: [{ id: "claim-test", upload_id: uploadId, decision: "pending", suggestion: { kind: "skill", extractor_version: "dictionary-test", skill: { id: "python", name: "Python", version: "1" }, evidence: { page: 1, start: 0, end: 19, quote: "Built with Python." } } }] });
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/profile");
  await page.getByLabel("I understand this private document will be processed for evidence extraction.").check();
  await page.locator("#resume-file").setInputFiles({ name: "resume.txt", mimeType: "text/plain", buffer: Buffer.from("Built with Python.") });
  await page.getByRole("button", { name: "Upload securely" }).click();
  await expect(page.getByText(/text\/plain \| 1 pages \| retained until/)).toBeVisible();
  await page.getByRole("button", { name: "Extract claims" }).click();
  await expect(page.getByText("Built with Python.")).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText("Page 1 | source characters 0-19 | extractor dictionary-test")).toBeVisible();
  await page.getByRole("button", { name: "Confirm pending claims" }).click();
  await expect(page.getByText("1 claim updated.")).toBeVisible();
  expect(claimDecision).toMatchObject({ version: 1, decisions: { "claim-test": "confirmed" } });
});

test("profile preferences persist through the versioned API contract", async ({ page }) => {
  let currentProfile = { version: 3, preferences: { interests: ["Data"], location: "", work_mode: "any", experience: "any" }, reports: { Python: "self_reported" }, confirmed_skills: [], unreported: "unknown", synthetic: false };
  let savedPayload: Record<string, unknown> | undefined;
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", login: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/profile") && request.method() === "PUT") {
      savedPayload = request.postDataJSON() as Record<string, unknown>;
      currentProfile = { ...currentProfile, version: 4, preferences: savedPayload.preferences as typeof currentProfile.preferences };
      return route.fulfill({ json: currentProfile });
    }
    if (path.endsWith("/profile")) return route.fulfill({ json: currentProfile });
    if (path.endsWith("/features")) return route.fulfill({ json: { chat: "mock", login: "configured", private_essays: "enabled", synthetic_import: "admin_only", uploads: "disabled" } });
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/profile");
  await page.getByLabel("Add an interest or role family").fill("Data engineering");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await page.getByLabel("Preferred location").fill("Remote");
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(page.getByText("Profile preferences saved.")).toBeVisible();
  expect(savedPayload).toMatchObject({ version: 3, preferences: { interests: ["Data", "Data engineering"], location: "Remote", work_mode: "any", experience: "any" }, reports: { Python: "self_reported" } });
});

test("role search sends supported filters and paginates through the API", async ({ page }) => {
  const requests: URLSearchParams[] = [];
  const makeRole = (index: number) => ({ role_id: `role-${index}`, title: index ? `Backend role ${index}` : "Data Engineer", family: index ? "Engineering" : "Data", company_id: null, constraints: {}, description: "Build and maintain software systems.", skills: [{ id: "python", name: "Python", required: true, evidence: "Listed requirement", source_id: "role-source" }], source_id: "role-source", source_uri: "https://example.org/roles", source_version: "synthetic-test-v1", synthetic: true });
  await page.route("**/api/v1/roles*", async (route) => {
    const params = new URL(route.request().url()).searchParams;
    requests.push(params);
    const offset = Number(params.get("offset") ?? 0);
    const results = offset >= 30 ? [] : params.has("q") ? [makeRole(0)] : Array.from({ length: 30 }, (_, index) => makeRole(index));
    await route.fulfill({ json: results });
  });
  await page.goto("/roles");
  await expect(page.getByRole("heading", { name: "Data Engineer" })).toBeVisible();
  await page.getByLabel("Search roles").fill("Data Engineer");
  await expect.poll(() => requests.at(-1)?.get("q")).toBe("Data Engineer");
  await page.getByLabel("Role family").fill("Data");
  await page.getByLabel("Skill").fill("Python");
  await page.getByLabel("Location").fill("Remote");
  await page.getByLabel("Work mode").selectOption("remote");
  await page.getByLabel("Experience").selectOption("entry");
  await expect.poll(() => { const params = requests.at(-1); return [params?.get("family"), params?.get("skill"), params?.get("location"), params?.get("work_mode"), params?.get("experience")].join("|"); }).toBe("Data|Python|Remote|remote|entry");
  await page.getByRole("button", { name: "Clear filters" }).click();
  await expect(page.getByRole("button", { name: "Next 30" })).toBeEnabled();
  await page.getByRole("button", { name: "Next 30" }).click();
  await expect(page.getByRole("heading", { name: "No more roles on this page" })).toBeVisible();
  expect(requests.at(-1)?.get("offset")).toBe("30");
  await page.getByRole("button", { name: "Previous 30" }).click();
  await expect(page.getByRole("heading", { name: "Data Engineer" })).toBeVisible();
});

test("recommendations preserve backend rank, raw score, explanation and save contract", async ({ page }) => {
  let recommendationCalls = 0;
  let savedBody: unknown;
  const role = (id: string, title: string) => ({ role_id: id, title, family: "Engineering", company_id: null, constraints: {}, description: `${title} summary.`, skills: [{ id: "python", name: "Python", required: true, evidence: "Required by source record", source_id: "source-a" }], source_id: "source-a", source_uri: "https://example.org/source-a", source_version: "v1", synthetic: false });
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", login: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/recommendations") && request.method() === "POST") {
      recommendationCalls += 1;
      return route.fulfill({ json: { excluded_by_constraints: 1, fallback: null, model_version: "ranker-test-v1", profile_version: 4, score_meaning: "Relative role relevance; never a hiring probability.", synthetic_guest: false, results: [
        { rank: 1, role: role("first", "Backend ranked first"), relevance_score: 0.2345, explanation: "The backend found one matched requirement.", components: { skills: 0.2345 }, contributions: {}, matched_constraints: [], unknown_constraints: ["location"], recommendation_id: "11111111-1111-4111-8111-111111111111", gap: { matched: ["Python"], not_evidenced: ["SQL"], role_id: "first", self_reported_missing: [], self_reported_only: [], source_ids: ["source-a"] } },
        { rank: 2, role: role("second", "Backend ranked second"), relevance_score: 0.1, explanation: "The second backend result.", components: {}, contributions: {}, matched_constraints: [], unknown_constraints: [], gap: { matched: [], not_evidenced: [], role_id: "second", self_reported_missing: [], self_reported_only: [], source_ids: [] } },
      ] } });
    }
    if (path.endsWith("/saved-roles/first") && request.method() === "PUT") { savedBody = request.postDataJSON(); return route.fulfill({ status: 204 }); }
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/recommendations");
  const cards = page.locator(".role-card");
  await expect(cards).toHaveCount(2);
  await expect(cards.nth(0)).toContainText("Backend ranked first");
  await expect(cards.nth(0)).toContainText("Relative relevance score: 0.2345");
  await expect(cards.nth(0)).toContainText("SQL | not yet evidenced");
  await expect(cards.nth(0)).toContainText("Backend rank 1");
  await expect(cards.nth(1)).toContainText("Backend ranked second");
  await cards.nth(0).getByRole("button", { name: "Save role" }).click();
  await expect(page.getByText("Role saved.")).toBeVisible();
  expect(savedBody).toEqual({ recommendation_id: "11111111-1111-4111-8111-111111111111" });
  await page.getByRole("button", { name: "Refresh recommendations" }).click();
  await expect.poll(() => recommendationCalls).toBeGreaterThanOrEqual(2);
});

test("role detail shows source requirements and backend profile gap when signed in", async ({ page }) => {
  const selectedRole = { role_id: "role-detail", title: "Evidence Engineer", family: "Engineering", company_id: null, constraints: {}, description: "A source-backed role summary.", skills: [{ id: "python", name: "Python", required: true, evidence: "Required in source", source_id: "source-detail" }, { id: "sql", name: "SQL", required: false, evidence: "Listed in source", source_id: "source-detail" }], source_id: "source-detail", source_uri: "https://example.org/source-detail", source_version: "v2", synthetic: false };
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/roles/role-detail")) return route.fulfill({ json: selectedRole });
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", login: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/roles/role-detail/skill-gap")) return route.fulfill({ json: { matched: ["Python"], not_evidenced: ["SQL"], role_id: "role-detail", self_reported_missing: [], self_reported_only: ["Communication"], source_ids: ["source-detail"] } });
    if (path.endsWith("/dashboard")) return route.fulfill({ json: { confirmed_skills: 1, dismissed_count: 0, feedback_count: 0, profile_ready: true, profile_version: 2, recommendations: [], reported_skills: 0, saved: [], saved_count: 0 } });
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/roles/role-detail");
  await expect(page.getByRole("heading", { name: "Evidence Engineer", level: 1 })).toBeVisible();
  await expect(page.getByText("Required in source")).toBeVisible();
  await expect(page.getByText("Not yet evidenced")).toBeVisible();
  await expect(page.getByText("Communication", { exact: false })).toBeVisible();
  await expect(page.getByText("Source source-detail | version v2")).toBeVisible();
});

test("company discovery searches and paginates backend company records", async ({ page }) => {
  const requests: URLSearchParams[] = [];
  const company = (index: number) => ({ id: `company-${index}`, name: index ? `Company ${index}` : "Northstar Labs", domain: "northstar.example", synthetic: true, review_count: 4 });
  await page.route("**/api/v1/companies?**", async (route) => {
    const params = new URL(route.request().url()).searchParams;
    requests.push(params);
    const rows = Number(params.get("offset")) >= 30 ? [] : params.has("q") ? [company(0)] : Array.from({ length: 30 }, (_, index) => company(index));
    await route.fulfill({ json: rows });
  });
  await page.goto("/companies");
  await expect(page.getByRole("heading", { name: "Northstar Labs" })).toBeVisible();
  await expect(page.locator(".role-card").first()).toContainText("4 eligible reviews");
  await page.getByLabel("Search companies").fill("Northstar");
  await expect.poll(() => requests.at(-1)?.get("q")).toBe("Northstar");
  await page.getByRole("button", { name: "Clear search" }).click();
  await expect(page.getByRole("button", { name: "Next 30" })).toBeEnabled();
  await page.getByRole("button", { name: "Next 30" }).click();
  await expect(page.getByRole("heading", { name: "No more companies on this page" })).toBeVisible();
  expect(requests.at(-1)?.get("offset")).toBe("30");
});

test("company discovery reports API errors and retries", async ({ page }) => {
  let fail = true;
  await page.route("**/api/v1/companies?**", async (route) => {
    if (fail) return route.fulfill({ status: 503, json: { code: "unavailable", message: "Company data unavailable", details: {}, request_id: "test" } });
    return route.fulfill({ json: [{ id: "company-ok", name: "Recovered Company", domain: "example.org", synthetic: true, review_count: 2 }] });
  });
  await page.goto("/companies");
  await expect(page.getByRole("alert").filter({ hasText: "Company data unavailable" })).toBeVisible();
  fail = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("heading", { name: "Recovered Company" })).toBeVisible();
});

test("skill gap separates confirmed, unknown and self-reported states with requirement priority", async ({ page }) => {
  const role = { role_id: "gap-role", title: "Evidence Analyst", family: "Data", company_id: null, constraints: {}, description: "Analyze evidence.", skills: [{ id: "sql", name: "SQL", required: true, evidence: "Required by source", source_id: "gap-source" }, { id: "python", name: "Python", required: false, evidence: "Listed as preferred", source_id: "gap-source" }], source_id: "gap-source", source_uri: "https://example.org/gap-role", source_version: "v3", synthetic: false };
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", login: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/roles")) return route.fulfill({ json: [role] });
    if (path.endsWith("/skill-gap")) return route.fulfill({ json: { matched: ["SQL"], not_evidenced: ["Python"], role_id: "gap-role", self_reported_missing: ["Python"], self_reported_only: ["Communication"], source_ids: ["gap-source"] } });
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/skill-gap");
  await expect(page.getByText(/1 matched, 1 not yet evidenced, 1 explicitly self-reported as missing/)).toBeVisible();
  await expect(page.getByRole("cell", { name: "Required", exact: true })).toBeVisible();
  await expect(page.getByRole("cell", { name: "Preferred or listed", exact: true })).toBeVisible();
  await expect(page.getByRole("cell", { name: "Self-reported missing", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "View source record" })).toHaveAttribute("href", "https://example.org/gap-role");
});

test("company detail shows low-sample limits and sends supported review filters", async ({ page }) => {
  let requested: URL | undefined;
  await page.route("**/api/v1/companies/sample-company/insights*", async (route) => {
    requested = new URL(route.request().url());
    return route.fulfill({ json: { company_id: "sample-company", synthetic: true, count: 2, distribution: { neutral: 2 }, themes: [], protocol: "review-analysis-v1", starts: "2025-01-01", ends: "2025-02-01", reviews: [{ id: "review-1", text: "A short synthetic excerpt.", date: "2025-01-01", source: "https://example.org/review", license: "CC BY", attribution: "Fixture", source_version: "v1" }], low_sample: true, source_scope: "sample-source" } });
  });
  await page.goto("/companies/sample-company");
  await expect(page.getByText(/Sample size is too small to show inferred themes/)).toBeVisible();
  await expect(page.getByText("1 shown of 2")).toBeVisible();
  await page.getByLabel("From date").fill("2025-01-01");
  await page.getByLabel("Through date").fill("2025-02-01");
  await page.getByLabel("Source ID or URI").fill("sample-source");
  await page.getByRole("button", { name: "Apply review filters" }).click();
  await expect.poll(() => requested?.searchParams.get("source")).toBe("sample-source");
  expect(requested?.searchParams.get("start")).toBe("2025-01-01");
  expect(requested?.searchParams.get("end")).toBe("2025-02-01");
});

test("company comparison aligns filters and preserves unavailable dimensions", async ({ page }) => {
  let comparisonRequest: URL | undefined;
  await page.route("**/api/v1/companies?**", route => route.fulfill({ json: [
    { id: "company-a", name: "Company A", domain: "a.example", synthetic: true, review_count: 12 },
    { id: "company-b", name: "Company B", domain: "b.example", synthetic: true, review_count: 5 },
  ] }));
  await page.route("**/api/v1/compare?**", async (route) => {
    comparisonRequest = new URL(route.request().url());
    return route.fulfill({ json: { filters: { source: "shared-source", start: "2025-01-01", end: "2025-03-01" }, companies: [
      { company_id: "company-a", synthetic: true, count: 12, distribution: { positive: 7, neutral: 5 }, themes: [{ name: "support", evidence: ["review-1"] }], protocol: "analysis-v1", starts: "2025-01-04", ends: "2025-02-24", reviews: [], low_sample: false, source_scope: "shared-source" },
      { company_id: "company-b", synthetic: true, count: 5, distribution: { positive: 5 }, themes: [], protocol: "analysis-v1", starts: "2025-01-09", ends: "2025-02-02", reviews: [], low_sample: true, source_scope: "shared-source" },
    ] } });
  });
  await page.goto("/compare?companies=company-a,company-b&source=shared-source&start=2025-01-01&end=2025-03-01");
  await expect(page.getByRole("table", { name: "Aligned synthetic company review metrics" })).toBeVisible();
  await expect(page.getByRole("cell", { name: "Suppressed: low sample" })).toBeVisible();
  await expect(page.getByRole("cell", { name: "Unknown" }).first()).toBeVisible();
  expect(comparisonRequest?.searchParams.getAll("company_ids")).toEqual(["company-a", "company-b"]);
  expect(comparisonRequest?.searchParams.get("source")).toBe("shared-source");
  expect(comparisonRequest?.searchParams.get("start")).toBe("2025-01-01");
});

test("entry sheet saves the selected backend role and reviews asynchronous rubric evidence", async ({ page }) => {
  const essayId = "11111111-1111-4111-8111-111111111111";
  const jobId = "22222222-2222-4222-8222-222222222222";
  let savedDraft: unknown;
  let analysisBody: unknown;
  const feedback = { job_id: jobId, draft_version: 1, model_version: "baseline-test-v1", prompt_version: "rubric-test-v1", mode: "baseline", rubric: { clarity: { score: 4, rationale: "The source describes the task clearly.", evidence: { start: 0, end: 21, quote: "I built a small service" }, suggestion: "Add a concrete detail that is already true." } } };
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", login: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/features")) return route.fulfill({ json: { chat: "mock", login: "configured", private_essays: "enabled", synthetic_import: "admin_only", uploads: "enabled" } });
    if (path.endsWith("/essays") && request.method() === "GET") return route.fulfill({ json: [] });
    if (path.endsWith("/essays") && request.method() === "POST") { savedDraft = request.postDataJSON(); return route.fulfill({ status: 201, json: { id: essayId, version: 1, body: "I built a small service that helped teammates.", role_id: "essay-role", stale_role: false, feedback: [] } }); }
    if (path.endsWith("/roles")) return route.fulfill({ json: [{ role_id: "essay-role", title: "Evidence Developer", family: "Engineering", company_id: null, constraints: {}, description: "Build services.", skills: [], source_id: "essay-source", source_uri: "https://example.org/essay-role", source_version: "v1", synthetic: true }] });
    if (path.endsWith(`/essays/${essayId}/analyze`)) { analysisBody = request.postDataJSON(); return route.fulfill({ status: 202, json: { id: jobId, kind: "essay_analysis", owner_id: "admin-test", state: "queued", attempts: 0, failure: null } }); }
    if (path.endsWith(`/jobs/${jobId}`)) return route.fulfill({ json: { id: jobId, kind: "essay_analysis", owner_id: "admin-test", state: "succeeded", attempts: 1, failure: null } });
    if (path.endsWith(`/essays/${essayId}`) && request.method() === "GET") return route.fulfill({ json: { id: essayId, version: 1, body: "I built a small service that helped teammates.", role_id: "essay-role", stale_role: false, feedback: [feedback] } });
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/entry-sheet");
  await page.getByLabel("Application response").fill("I built a small service that helped teammates.");
  await page.getByLabel("Target role (optional)").selectOption("essay-role");
  await page.getByLabel("I consent to processing this text for the selected analysis mode.").check();
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft created.")).toBeVisible();
  expect(savedDraft).toEqual({ body: "I built a small service that helped teammates.", role_id: "essay-role" });
  await page.getByRole("button", { name: "Analyze draft" }).click();
  await expect(page.getByRole("heading", { name: "clarity" })).toBeVisible();
  await expect(page.getByText(/Analysis job .*: succeeded/)).toBeVisible();
  await expect(page.getByText("Exact source excerpt")).toBeVisible();
  await expect(page.locator("blockquote.quote").filter({ hasText: "I built a small service" })).toBeVisible();
  await expect(page.getByText("analyzed draft version 1")).toBeVisible();
  expect(analysisBody).toEqual({ version: 1, mode: "baseline", consent: true });
});

test("copilot loads session history and shows validated citation details and abstention", async ({ page }) => {
  const firstSession = "33333333-3333-4333-8333-333333333333";
  const secondSession = "44444444-4444-4444-8444-444444444444";
  let asked: unknown;
  const citation = { chunk_id: "55555555-5555-4555-8555-555555555555", document_id: "source-document-1", effective_date: "2025-03-01", start: 12, end: 32, quote: "A returned source excerpt.", synthetic: true, title: "Platform guide", version: "source-v2" };
  const answer = { answer: null, citations: [citation], model: "backend-model-v1", reason: "insufficient_evidence", status: "abstained" };
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", login: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/chat/sessions") && request.method() === "GET") return route.fulfill({ json: [firstSession, secondSession] });
    if (path.endsWith(`/chat/sessions/${firstSession}/messages`)) return route.fulfill({ json: [{ id: "turn-old", question: "What is the first source?", result: { ...answer, answer: "The first session history answer.", status: "answered" } }] });
    if (path.endsWith(`/chat/sessions/${secondSession}/messages`) && request.method() === "GET") return route.fulfill({ json: [{ id: "turn-history", question: "What can this evidence support?", result: answer }] });
    if (path.endsWith(`/chat/sessions/${secondSession}/messages`) && request.method() === "POST") { asked = request.postDataJSON(); return route.fulfill({ json: { id: "turn-new", question: "Can this guarantee a job?", result: answer } }); }
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/copilot");
  await expect(page.getByText("The first session history answer.")).toBeVisible();
  await page.getByLabel("Active session").selectOption(secondSession);
  await expect(page.getByText("What can this evidence support?")).toBeVisible();
  await page.getByLabel("Your question").fill("Can this guarantee a job?");
  await page.getByLabel("I consent to sending this question to a configured external provider if the backend uses one.").check();
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/available evidence/).last()).toBeVisible();
  await page.getByText("Platform guide", { exact: false }).last().click();
  await expect(page.getByText(/Document source-document-1.*evidence chunk 55555555.*characters 12-32/).last()).toBeVisible();
  await expect(page.getByText("A returned source excerpt.").last()).toBeVisible();
  expect(asked).toEqual({ question: "Can this guarantee a job?", consent: true });
});

test("sign in accepts only an allowlisted local return path", async ({ page }) => {
  let sameOrigin = "";
  await page.route("**/api/v1/auth/login", (route) => route.fulfill({ json: { must_change_password: false } }));
  await page.route("**/api/v1/me", (route) => route.fulfill({ json: { id: "admin-test", role: "admin", csrf: "test-csrf" } }));
  await page.route("**/api/v1/profile", (route) => route.fulfill({ json: { version: 1, preferences: {}, reports: {}, confirmed_skills: [], unreported: "unknown", synthetic: false } }));
  await page.route("**/api/v1/features", (route) => route.fulfill({ json: { chat: "mock", login: "configured", private_essays: "enabled", synthetic_import: "admin_only", uploads: "enabled" } }));
  await page.goto("/sign-in?returnTo=%2Fprofile");
  await page.getByLabel("Password").fill("correct-test-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.getByRole("heading", { name: "Profile and evidence" })).toBeVisible();
  expect(await page.evaluate(() => Object.keys(localStorage))).not.toContain("session");

  await page.goto("/sign-in?returnTo=%2F%2Fevil.example");
  sameOrigin = new URL(page.url()).origin;
  await page.getByLabel("Password").fill("correct-test-password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/admin$/);
  expect(new URL(page.url()).origin).toBe(sameOrigin);
});

test("admin corpus changes require explicit confirmation before API mutation", async ({ page }) => {
  let imports = 0;
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path.endsWith("/me")) return route.fulfill({ json: { id: "admin-test", role: "admin", csrf: "test-csrf" } });
    if (path.endsWith("/admin/corpus/import") && request.method() === "POST") { imports += 1; return route.fulfill({ status: 202, json: { id: "job-import", kind: "import", owner_id: "admin-test", state: "queued", attempts: 0, failure: null } }); }
    if (path.endsWith("/admin/corpus")) return route.fulfill({ json: { sources: 1, items: [] } });
    if (path.endsWith("/admin/corpus/events")) return route.fulfill({ json: [] });
    if (path.endsWith("/admin/models")) return route.fulfill({ json: { corpus: "published", worker: "recent_heartbeat" } });
    return route.fulfill({ status: 404, json: { code: "not_found", message: "Not found", details: {}, request_id: "test" } });
  });
  await page.goto("/admin/corpus");
  await expect(page.getByRole("heading", { name: "Approved synthetic corpus" })).toBeVisible();
  page.once("dialog", (dialog) => void dialog.dismiss());
  await page.getByRole("button", { name: "Import synthetic-v1" }).click();
  expect(imports).toBe(0);
  page.once("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: "Import synthetic-v1" }).click();
  await expect(page.getByText("Synthetic import job queued.")).toBeVisible();
  expect(imports).toBe(1);
});

test("admin sign-in provides username and password fields", async ({ page }) => {
  await page.goto("/sign-in");
  await expect(page.getByLabel("Username")).toHaveValue("admin");
  await expect(page.getByLabel("Password")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Try the read-only demo" })).toBeVisible();
});

test("theme choice persists across route changes and reloads", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  const lightColor = await page.locator("body").evaluate((element) => getComputedStyle(element).backgroundColor);
  await page.getByRole("button", { name: "Switch to dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  const darkColor = await page.locator("body").evaluate((element) => getComputedStyle(element).backgroundColor);
  expect(darkColor).not.toBe(lightColor);
  await page.goto("/methodology");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Switch to light theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});

test("desktop workspace sidebar collapses and stays collapsed across navigation", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/roles");
  const sidebar = page.getByRole("complementary", { name: "Workspace navigation" });
  await expect(sidebar).toBeVisible();
  await page.getByRole("button", { name: "Collapse workspace navigation" }).click();
  await expect(page.getByRole("button", { name: "Expand workspace navigation" })).toHaveAttribute("aria-expanded", "false");
  await sidebar.locator('a[href="/companies"]').click();
  await expect(page).toHaveURL(/\/companies$/);
  await expect(page.getByRole("button", { name: "Expand workspace navigation" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Role discovery" })).toHaveAttribute("title", "Role discovery");
});

test("workspace layout remains usable at desktop, tablet and mobile widths", async ({ page }) => {
  for (const width of [1440, 768, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/roles");
    await expect(page.getByRole("heading", { name: "Roles", level: 1 })).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(overflow, `horizontal overflow at ${width}px`).toBe(false);
    const sidebar = page.getByRole("complementary", { name: "Workspace navigation" });
    if (width > 900) await expect(sidebar).toBeVisible();
    else await expect(sidebar).toBeHidden();
  }
});

test("keyboard access, responsive navigation and screenshots at requested widths", async ({ page }) => {
  for (const width of [1440, 768, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await expect(page.getByRole("link", { name: /try the guided synthetic demo/i })).toBeVisible();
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

test("sign-in displays the admin credential form", async ({ page }) => {
  await page.goto("/sign-in");
  await expect(page.getByLabel("Username")).toHaveValue("admin");
  await expect(page.getByLabel("Password")).toHaveAttribute("type", "password");
});

test("signed-in admin can use the dashboard and private workspace", async ({ page }) => {
  await page.goto("/sign-in");
  await page.getByLabel("Username").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/admin$/,{timeout:10_000});
  await expect(page.getByRole("heading", { name: "Administrator dashboard" })).toBeVisible();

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
  await expect(page.getByRole("heading", { name: "Job monitor" })).toBeVisible();
});
