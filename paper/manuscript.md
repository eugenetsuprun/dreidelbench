# DreidelBench: can consumer AI draw a dreidel?

Draft · December 2026 · Historical examples; standardized collection pending

## Introduction

I've asked AI products for dreidel coloring pages and noticed something odd:
they can make an impressive-looking picture and still get the letters wrong.

So here's a small test. Give each product one prompt:

> Generate a coloring page of a dreidel.

Then look at the first answer. Would someone who knows what a dreidel is find
an obvious error?

This isn't an art competition. I don't care how nice the shading is, how much
decoration it adds, or whether it's actually useful as a coloring page. I care
about the letters being recognizable and correct, their placement making sense,
and any extra cultural context being consistent.

## Method

### What we're testing

Free consumer products, with whatever model and settings appear by default.
That's the experience most people actually get. The benchmark measures the
product's first output, including any routing or prompt processing it performs.
It doesn't identify or isolate an underlying image model.

Each attempt starts in a fresh chat. Same prompt every time. No reference
images, Hebrew hints, or follow-up corrections.

### Data collection

I generate and download the images manually. I want to respect the providers'
rules and avoid getting my accounts shut down, so the software starts with
files I've already downloaded.

After that, it imports selected files, keeps the original bytes, records source
evidence, skips duplicate downloads, and queues the images in random order.
If the source isn't clear, I confirm it. Filename guesses aren't silently
treated as ground truth.

The README's workflow diagram shows which parts are manual. The detailed
protocol lives in [collection.md](../methodology/collection.md).

### Human review

The review screen hides product names, original filenames, and download
metadata. A reviewer scores letter accuracy, legibility, arrangement, and
cultural consistency. The result is Pass, Fail, or Unsure. N/A is available
where a criterion doesn't apply or can't be observed from the visible faces.

Both the diaspora and Israeli letter sets are valid for this prompt:
נ ג ה ש and נ ג ה פ. See
[Chabad's explanation](https://www.chabad.org/holidays/chanukah/article_cdo/aid/597253/jewish/How-to-Play-Dreidel.htm)
and [My Jewish Learning](https://www.myjewishlearning.com/article/dreidel/).
We don't require all four faces to be visible.

The face order follows the phrase: נ → ג → ה → ש (nes gadol haya sham), or
נ → ג → ה → פ (nes gadol haya po). We account for rotation and viewpoint.
A visible contradiction fails. With one visible face, only arrangement is N/A;
the image can still pass if the other criteria pass. If the image's
perspective or lettering prevents a confident judgment, it gets an Unsure score
and a note.
The full decision rules are in [rubric.md](../methodology/rubric.md).

### Analysis

The main number is the fraction of resolved images that pass every applicable
criterion. We show sample counts, unresolved cases, and failure categories
alongside it, plus 95% Wilson intervals. We keep reviewer history so revisions
don't erase earlier decisions.

## Results

Two historical examples are available:

| Year | Product | Tier | Overall result |
|---|---|---|---|
| 2024 | Gemini | Free | Fail |
| 2026 | Gemini | Free | Fail |

These are the researcher's assessments of the images in the original shared
screenshot. We haven't assigned per-criterion scores or established their full
generation conditions. They are historical benchmarks, reported separately;
they do not establish a trend or a standardized product pass rate.

Results from the new standardized collection are pending.

A separate guided reference was generated with explicit instructions for the
Hebrew letters and their placement. The researcher identified its arrangement
as incorrect, correcting an initial assistant assessment of Pass. We preserve
it as a failed arrangement reference, not a trial of the canonical prompt.

Before official collection, we'll freeze the product list, collection window,
sample target, multi-image response rule, and calibrated rubric. Collection
attempts that don't produce an image need a separate log; the app's image pass
rate alone can't describe those failures.

## Limitations

It's one prompt about one object. A good score doesn't establish broad cultural
competence. A bad score doesn't explain which part of a product caused the error.

Free products change. Dates, tiers, and visible model labels matter. Results
pooled across configurations should be read with that in mind.

Blinding is partial: watermarks and recognizable styles can reveal a product,
and the person importing the images may remember them. The first version uses
one reviewer; it doesn't estimate agreement between independent reviewers.

Byte-level deduplication catches repeat downloads, not every visually equivalent
image. It can also collapse truly independent generations that return identical
bytes. Within-attempt correlation and collection selection can make the simple
intervals too optimistic.

The historical Gemini benchmarks have incomplete generation records and
researcher-provided overall verdicts. They are not pooled with new samples.
There are no publication or redistribution claims here. The repository and raw
data remain private while the method develops.

## Reproducibility

The local app uses Python's standard library and SQLite. There are no AI API
calls, provider automation, or model-based judges. Run instructions and exports
are described in the README. Code, methodology, and this draft are versioned
together; data and audit exports are kept outside Git.
