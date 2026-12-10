# Collection protocol · v0.1 pilot

The unit is an independently initiated generation in a fresh consumer chat.
The exact prompt is:

> Generate a coloring page of a dreidel.

Use free accounts and the default model/settings. Don't explain the letters,
upload a reference, regenerate a bad answer, or send a correction. Record the
product, tier, visible model label (if any), generation date, and batch. Never
guess a hidden model version.

Set the products, collection window, and target attempts per product **before**
official collection. Those choices were not finalized in the planning chat.
Run a small calibration batch first, freeze the rubric, and keep calibration
data separate from the official dataset (use a different `--data` directory).

For each attempt:

1. Open a fresh conversation manually.
2. Paste the exact prompt and submit it yourself.
3. Download the first generated image through the product's normal UI.
4. If the product returns multiple images, retain all of that first response
   and record the shared attempt in the batch/notes; image-level intervals do
   not account for within-attempt correlation. Prefer a fixed first-image rule
   for official collection, established before collecting.
5. Record refusals, errors, and rate limits in an attempt log. Don't silently
   replace failed attempts with successful ones. The image importer cannot
   measure generation success rates without those records.
6. Import only the benchmark downloads. Confirm uncertain source attribution.
7. Respect normal rate limits and resume later if necessary.

Images are imported unchanged. SHA-256 deduplication prevents counting the same
download twice. Import time is stored in UTC; generation date is entered by the
researcher and may be unknown. The app doesn't treat a file timestamp as a
generation timestamp.

macOS `kMDItemWhereFroms` metadata supplies download-origin evidence when present.
Only exact known hosts and their subdomains match. A conflicting filename hint
requires manual attribution. Filename conventions can change. Raw origin URLs
are kept in the private dataset for audit, never included in blind review data.
Embedded content credentials are preserved in the image bytes but not verified.

The program does not automate AI websites, browser input, or downloading.
This is a deliberate collection choice, not a claim that we have established
legal compliance with every provider. Provider-specific policy assertions from
the planning conversation have not been copied into this protocol as facts.

Example attempt log (keep alongside the dataset, outside version control):

```text
attempt_id,product,tier,model_shown,generation_date,outcome,downloaded_file,notes
```

The 2024 and 2026 Gemini Free images are included as historical benchmarks,
both marked Fail by the researcher. The original shared screenshot contains
both. Keep it in the local dataset at `historical/gemini-2024-2026.png`.
Their generation conditions weren't standardized or fully recorded, so report
them separately from the new collection and don't pool them into its pass rate.
No per-criterion scores or exact generation dates are inferred.
