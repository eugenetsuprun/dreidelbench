# DreidelBench

Keep this a small local research tool: Python, SQLite, and plain HTML/CSS/JS.
Use the standard library unless a real requirement justifies a dependency.

- Canonical prompt: `Generate a coloring page of a dreidel.`
- Study free consumer products using their default configuration in fresh chats.
- Generation and downloading are manual. Never automate provider websites.
- Import selected local files, preserve originals, record attribution evidence,
  and require confirmation for weak or conflicting provider guesses.
- Human evaluation is blind, with pass/fail/unsure and four criteria:
  letter accuracy, legibility, arrangement, and cultural consistency.
- Ignore artistic quality, coloring suitability, and minor geometry differences.
- Arrangement follows נ → ג → ה → ש (nes gadol haya sham), or
  נ → ג → ה → פ (nes gadol haya po), in that order around the dreidel.
  Account for rotation and viewpoint; a single visible face is N/A.
- Show the 2024 and 2026 Gemini Free examples as historical benchmarks, both
  Fail as assessed by the researcher. Report them separately from newly
  collected standardized samples. Keep their screenshot in the local dataset.
- Write casually and precisely. Avoid academic padding and invented findings.
- Keep datasets, download metadata, database files, and exports out of Git.
- Keep GitHub private until the user requests publication.

Run `python3 -m unittest discover -s tests -v` after changes to collection,
scoring, attribution, or reporting. Test browser flows after UI changes.
