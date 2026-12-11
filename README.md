# DreidelBench

Can consumer AI draw a dreidel with the right Hebrew letters in the right places?

I reviewed 30 distinct dreidel coloring pages from ChatGPT, Gemini, and Claude. After revisiting the scores, Claude passed 4 of 10, ChatGPT 2 of 10, and Gemini 1 of 10. This was a pilot with one reviewer and incomplete records of generation settings.

| Product | Passed | Failed |
|---|---:|---:|
| Claude | 4 / 10 | 6 |
| ChatGPT | 2 / 10 | 8 |
| Gemini | 1 / 10 | 9 |

- [Pilot report](paper/manuscript.md) · [Leaderboard graphic](figures/dreidelbench-leaderboard.png)
- [LinkedIn graphic](figures/dreidelbench-linkedin.png) · 2400 × 3000 PNG, with actual reviewed samples
- [Failure examples](methodology/failure-examples.md)
- [Sample files and annotations](datasets/2026-12-pilot/)
- [Scoring rubric](methodology/rubric.md) and [collection protocol](methodology/collection.md)

## Review images locally

Run `python3 -m dreidelbench` with Python 3.10 or later and open [DreidelBench](http://127.0.0.1:8787). The app imports local raster images, hides source labels in the review queue, and saves Pass/Fail ratings with checkbox reasons. Any one reason fails the image. The checked-in pilot includes the original SVGs and PDFs, which were rendered to PNG for review.

Use `--data /path/to/dataset` to open an existing SQLite dataset. Run `python3 -m unittest discover -s tests -v` to test the app.

Open **Review scores** to browse all saved samples, filter by product or score,
and inspect reasons and notes. **Edit score and notes** reopens that sample with
its previous selections filled in. Saving adds a new review, keeps earlier
scores in **Previous scores and notes**, and updates the live results.
