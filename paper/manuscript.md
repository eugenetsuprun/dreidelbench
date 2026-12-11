# Can consumer AI draw a dreidel?

DreidelBench pilot · December 2026

I looked at 30 dreidel coloring pages and asked one question: would someone who knows dreidels notice an error?

## What passed

| Product | Pass | Fail | Pass rate | 95% Wilson interval |
|---|---:|---:|---:|---:|
| Claude | 6 | 4 | 60% | 31–83% |
| ChatGPT | 3 | 7 | 30% | 11–60% |
| Gemini | 3 | 7 | 30% | 11–60% |
| Total | 12 | 18 | 40% | |

Claude had the most passes in this batch. The intervals are wide, and the collection conditions were incompletely recorded.

## What went wrong

| Product | Wrong, missing, or repeated letters | Illegible letters | Wrong face order | Cultural mismatch |
|---|---:|---:|---:|---:|
| Claude | 3 | 0 | 0 | 1 |
| ChatGPT | 3 | 2 | 3 | 1 |
| Gemini | 6 | 0 | 0 | 5 |

One image can have several reasons. Letter accuracy was the most common reason overall, marked on 12 images. Gemini had six letter-accuracy failures and five cultural mismatches. The three recorded face-order failures were on ChatGPT images. [See annotated examples](../methodology/failure-examples.md).

## How the pilot worked

The intended prompt was “Generate a coloring page of a dreidel.” I downloaded outputs manually. The pilot used 10 distinct drawings per product. Duplicate files were removed, and the remaining raster images, SVGs, and PDFs were visually compared. SVG and PDF files were rendered for review.

One reviewer rated each illustration Pass or Fail. The review screen hid product names and filenames. A single failure reason was enough to fail the illustration. The reviewer judged visible letters, legibility, face order, and cultural details. Both the diaspora and Israeli letter sets were accepted. A single visible face could pass. Artistic quality was outside the rubric.

Product tiers, model versions, and generation settings were not independently verified for this batch. Product identity could still be guessed from the artwork or a watermark. These rates describe the cultural accuracy of the downloaded images in this pilot.

The [original samples and final ratings](../datasets/2026-12-pilot/) and [scoring rubric](../methodology/rubric.md) are checked in alongside the report.
