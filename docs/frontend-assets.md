# Frontend asset and license record

The CareerLens frontend uses no third-party image, illustration, icon, or font assets. Its decorative hero shapes and charts are built with CSS; text uses system fonts. No remote font or decorative asset request is made by the site.

No repository-wide license file was found during the final audit. Do not infer redistribution rights from repository visibility. Playwright is a test dependency. No screenshot or recording is included in this handoff.

| Material | Source and attribution | Review boundary |
|---|---|---|
| Occupational data | O*NET® 31.1 Database, U.S. Department of Labor, Employment and Training Administration, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Changes include record filtering, partition assignment, TF-IDF/model ranking and browser-catalog conversion. Not endorsed by USDOL/ETA. Attribution appears on `/occupations`. See [data card](data-card-onet-31-1.md). |
| Fictional roles, guides, companies, reviews and offline cases | CareerLens synthetic generator v1, seed 27041, [manifest](../backend/data/synthetic-v1/manifest.json) | `LicenseRef-CareerLens-Synthetic-Internal`, internal fixtures only |
| MiniLM tokenizer and ONNX weights | [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41), upstream Apache-2.0 model card | Downloaded separately and bundled in production backend builds. Review notices and redistribution before publication. |
| Software and transitive packages | [Python lock](../backend/uv.lock), [npm lock](../frontend/package-lock.json), [Terraform provider lock](../infra/terraform/staging/.terraform.lock.hcl) | Retain upstream notices. Version locks and vulnerability scans do not establish license clearance. |
| Runtime images and trust bundle | [Backend](../backend/Dockerfile), [web](../frontend/Dockerfile), [Compose](../compose.yaml), Amazon RDS global CA bundle | Inventory OS components and confirm applicable terms before distributing images. |

Before adding a third-party asset, record its name, creator, source URL, version, license, required attribution, local file path, and any modifications here. Confirm the license permits the intended use before adding it.
