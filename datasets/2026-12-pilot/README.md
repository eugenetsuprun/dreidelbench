# December 2026 pilot dataset

This folder contains the 30 distinct sample files and one final Pass/Fail annotation per sample under rubric 0.3. Each of the three products contributed ten images. The `file` column in [annotations.csv](annotations.csv) points to the original PNG, JPEG, SVG, or PDF. The recorded SHA-256 hashes apply to those original bytes. SVG and PDF samples were rendered to PNG for the review screen.

`failure_reasons` lists checked reasons, separated by semicolons. See the [annotated examples](../../methodology/failure-examples.md) for the four labels. A blank reason field means the illustration passed.

[Results and limitations](../../paper/manuscript.md)
