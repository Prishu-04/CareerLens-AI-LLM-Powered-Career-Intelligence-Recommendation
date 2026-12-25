import assert from "node:assert/strict";
import test from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { CopilotSource } from "../lib/copilot-source.ts";

test("source fields remain inert and an unsupported answer is suppressed", () => {
  const quote = "<script>alert(1)</script> [click](javascript:alert(1))";
  const card = { synthetic: true, title: "<img onerror=alert(1)>", quote, start: 0,
    end: quote.length, version: "v1", document_id: "Mobile-guide-00", effective_date: "2022-01-01" };
  const result = { status: "answered", model: "mock", answer: quote, citations: [card] };
  const html = renderToStaticMarkup(CopilotSource({ result }));
  assert.match(html, /&lt;script&gt;/);
  assert.match(html, /Synthetic · Mobile-guide-00/);
  assert.doesNotMatch(html, /<(script|img|a)\b/);
  result.answer = "unsupported";
  assert.equal(renderToStaticMarkup(CopilotSource({ result })), "<p>Insufficient evidence.</p>");
});
