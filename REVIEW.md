# Adversarial review

Reviewed local imports, source attribution, scoring, undo, blinding, reports,
exports, and the historical/reference displays. Fixes in this pass:

| Problem | Fix |
|---|---|
| Old-rubric scores could appear in a report labeled with the new rubric | Exclude them from current statistics, flag them, and requeue them without altering history |
| A second tab could silently replace a review or attach Undo to another save | Check the expected review ID in the save transaction; return the actual saved ID; make Undo atomic |
| Malformed selected-file entries could crash import error handling | Validate input types and metadata, reject empty batches, and return per-file errors |
| Local reference/dataset files could be reimported as new samples | Reject imports from inside the dataset directory |
| Blind evaluation fetched source identities and could retain import messages | Fetch only the anonymous queue, clear stale messages and source rows, and avoid fetching collection state on Undo |
| Holding a shortcut could score successive images | Ignore repeated keydown events; refuse UI scoring until the image loads |
| Navigation during a pending request could leave the wrong screen open | Process the latest pending route after the request finishes |
| Report and audit queries could see different database states | Read each report/export within one SQLite snapshot |
| Generated reference was incorrectly described as a pass | Preserve the researcher's Fail/arrangement correction and exclude it from benchmark statistics |

Regression tests cover stale saves, old-rubric rescoring, malformed imports,
reference separation, source conflicts, duplicate downloads, review revisions,
Undo, exports, and cross-site request rejection. Browser checks cover saving,
Undo, rejecting a stale second-tab score, and displaying the failed reference.

Remaining practical limits: the browser handles raster decoding; the server's
format check is not a full image decoder. Blinding cannot hide watermarks or
erase a reviewer's memory. Source inference is not verified authorship. Exact-byte
deduplication does not detect re-encoded copies. These remain documented MVP
limits rather than claims of complete protection or scientific validity.
