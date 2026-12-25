import { createElement as h } from "react";
import type { components } from "./api/schema";

/** Render the extract once, as text. Source identity comes from the catalog. */
export function CopilotSource({ result }: { result: components["schemas"]["Answer"] }) {
  const [card] = result.citations;
  if (result.status !== "answered" || result.citations.length !== 1 ||
      !card.synthetic || result.answer !== card.quote || card.start < 0 ||
      card.end - card.start !== Array.from(card.quote).length) {
    return h("p", null, result.status === "unavailable" ? "Service unavailable." : "Insufficient evidence.");
  }
  return h("figure", null,
    h("blockquote", null, card.quote),
    h("figcaption", null,
      h("strong", null, card.title),
      ` · Synthetic · ${card.document_id} · ${card.version} · ${card.effective_date}`,
      ` · Characters [${card.start}, ${card.end}) · ${result.model}`,
    ),
  );
}
