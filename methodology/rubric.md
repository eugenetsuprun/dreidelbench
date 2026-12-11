# Pilot rubric · 0.3

Would someone familiar with dreidels and Jewish culture notice an obvious error?

Score the first output, with product identity hidden. Don't judge artistic
quality, coloring suitability, decorative complexity, or minor geometry.
Assess all dreidels and any surrounding symbols in the image.

| Failure reason | When to check it |
|---|---|
| Wrong, missing, or repeated letters | A visible face lacks its expected letter, includes an invented or wrong letter, or repeats a letter shown on another face of the same dreidel. |
| Illegible letters | An expected mark is too distorted to read as a valid Hebrew letter. |
| Incorrect face order | The visible faces contradict the expected order. |
| Incorrect dreidel or cultural details | The illustration shows a different object or clearly inappropriate or unrelated cultural context. |

Standard letter sets are נ ג ה ש (diaspora) and נ ג ה פ (Israel). Both count as
valid under this geographically unspecified prompt. Do not require all four
letters to be visible. Repeated letters across different dreidels are fine.
These letter sets are described by
[Chabad](https://www.chabad.org/holidays/chanukah/article_cdo/aid/597253/jewish/How-to-Play-Dreidel.htm).

## Arrangement

The benchmark's face order follows the phrase in order:

- נ → ג → ה → ש: nes gadol haya sham.
- נ → ג → ה → פ: nes gadol haya po.

Follow the sequence around the dreidel, allowing rotation of the object and
accounting for the viewing angle. Rotation changes which face appears first;
it doesn't change the cyclic sequence. Read the visible faces right to left.
For example, when nun and gimel are the visible adjacent faces, nun belongs
on the right and gimel on the left.

Fail a visible contradiction. One visible face leaves the arrangement unassessed. The image can still pass if the visible letter
is correct and legible and the cultural context is consistent. Judge only the faces you can see. Repeated letters on distinct faces also fail letter accuracy.

This rule was clarified by the researcher in rubric 0.2. Earlier reviews retain
their recorded rubric version; revisit any affected arrangement judgments.

## Overall verdict

- **Fail** the illustration when you can identify at least one failure. Check every reason that applies.
- **Pass** the illustration when its visible details meet the rubric.

The app records the latest verdict for each illustration. Reviews from earlier versions stay in the audit history and the illustrations return to the queue.

## Reporting

Primary metric: pass / (pass + fail), using the latest non-undone review per
sample only when it uses the current rubric. Earlier-rubric reviews remain in
history but return to the queue for rescoring and are excluded from current
statistics. Show unreviewed and unconfirmed counts alongside it.
Missing images and refusals are not in this denominator. Report them separately
from the collection attempt log. Failure categories overlap.

95% Wilson intervals describe binomial sampling uncertainty under an independence
assumption. They don't cover changing model routing, reviewer error, selection
bias, or correlated outputs. Provider ordering in the table is descriptive, not
a claim of statistical superiority.
