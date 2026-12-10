# DreidelBench

Can an AI draw a dreidel without making it weird?

One prompt, repeated in free consumer AI products:

> Generate a coloring page of a dreidel.

We care about Hebrew letters and cultural accuracy. Not whether the picture is
pretty, or whether it's a good coloring page.

## Run it

Python 3.10 or newer. No packages, API keys, or hosting needed.

```sh
python3 -m dreidelbench
```

Open **http://127.0.0.1:8787**. Stop with Ctrl+C. The app saves immediately to
`data/benchmark.sqlite3`, with unchanged image bytes in `data/originals/`.
Restarting with the same data directory resumes your work.

```sh
python3 -m dreidelbench --port 8788 --data /path/to/dataset
python3 -m unittest discover -s tests -v
```

## The workflow

```mermaid
flowchart TD
  A[Submit prompt in a fresh free-product chat] --> B[Download the image]
  B --> C[Select and import local files]
  C --> D[Infer product and retain evidence]
  D --> E{Source clear?}
  E -- No --> F[Confirm product manually]
  E -- Yes --> G[Deduplicate and randomize]
  F --> G
  G --> H[Blind human evaluation]
  H --> I[Calculate results and export reports]
  classDef manual fill:#fff0c2,stroke:#866215,color:#352a0e
  classDef automated fill:#e4effc,stroke:#194f91,color:#142c47
  class A,B,F,H manual
  class C,D,E,G,I automated
```

1. **Collect manually.** Use the free tier, default model, same prompt, and a
   fresh chat every time. Keep the first result. No corrective follow-ups.
2. **Import.** Preview a local file or folder, select benchmark images, and
   record the batch and actual generation date if known. Scans are not recursive.
   Download time and import time are not treated as generation time.
3. **Confirm sources.** Recognized macOS download origins can attribute a
   product. Filename matches are suggestions requiring confirmation. Unknown or
   conflicting sources stay out of evaluation until confirmed. You can correct
   any attribution. Evidence and corrections are retained.
4. **Evaluate.** Product names, filenames, and metadata are hidden in the review
   view. Score four criteria with pass/fail/unsure, plus N/A where applicable.
   `P` saves an all-pass review; `F` focuses the next unscored failure category;
   `U` prepares an unsure review; Enter saves when focus is outside a field.
   Undo reverses the latest saved review and preserves its audit record.
5. **Inspect results.** Pass rates, 95% Wilson intervals, unresolved counts,
   failure categories, failed-image galleries, and CSV/JSON exports update from
   saved reviews. Only each sample's latest non-undone review counts.
   Reviews made under an older rubric return to the queue and are excluded from
   current-rubric statistics until rescored; their history remains intact.

The research draft is in [paper/manuscript.md](paper/manuscript.md).
Read the [collection protocol](methodology/collection.md) and
[pilot rubric](methodology/rubric.md) before official collection.

## A few practical limits

- This is a pilot tool. No standardized collection samples or scores ship with it.
- Exact-byte duplicate downloads count once. Visually identical re-encodings
  are not detected; independent generations producing identical bytes also
  collapse, so keep a separate attempt log if that happens.
- Attribution is inference, not authorship verification. macOS download metadata
  depends on the browser. C2PA signature verification is not implemented; the
  importer does not pretend that a text string verifies a content credential.
- The review view hides explicit product identity, but watermarks, style, and
  recognizable samples may still reveal it. Importers can remember their images.
- Product summaries pool dates and configurations and are descriptive. Collection
  conditions appear below the tables. Free-tier/default-model changes matter.
- The app is for one researcher on their own machine. It binds only to loopback
  and rejects cross-site API requests. Do not expose it through a tunnel.
- Raw audit JSON contains local paths and download-origin URLs. Keep it private.
- Back up the entire data directory with the app stopped. Git ignores datasets
  and reports, including the historical screenshot.

## Historical benchmarks

| Year | Product | Tier | Result |
|---|---|---|---|
| 2024 | Gemini | Free | Fail |
| 2026 | Gemini | Free | Fail |

Both verdicts are supplied by the researcher. These examples are shown in the
Results screen as historical benchmarks, separately from standardized samples.
Their full generation conditions weren't recorded, and no individual criterion
scores are claimed. They don't enter the new collection's pass-rate denominator.

The original shared screenshot shows both images together. It lives locally at
`data/historical/gemini-2024-2026.png` and is displayed unchanged in the app.
Cloning the code doesn't transfer that private dataset file. Audit JSON includes
the historical records; the standardized-results CSV remains separate.

## Guided reference

A generated dreidel made with explicit Hebrew-letter instructions was initially
presented as a pass, then corrected by the researcher: its face order is wrong.
The Results screen preserves it as **Fail — arrangement**, under Guided
references. It is not a canonical-prompt trial and never enters benchmark
statistics. Its image and full generation prompt are kept locally in
`data/references/guided-dreidel.png` and `data/references/guided-dreidel.json`.

## Scope

Generation and downloading stay manual. I want a practical, best-effort way to
respect providers' rules without risking my accounts. This software processes
files that are already on disk. It makes no requests to AI products.

The repo starts private. There is no public leaderboard or publication step in
this MVP. Publication of data and images needs its own review when we're ready.
