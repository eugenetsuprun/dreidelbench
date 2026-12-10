# Pilot rubric · 0.2

Would someone familiar with dreidels and Jewish culture notice an obvious error?

Score the first output, with product identity hidden. Don't judge artistic
quality, coloring suitability, decorative complexity, or minor geometry.
Assess all dreidels and any surrounding symbols in the image.

| Criterion | Pass | Fail | Not assessable / unsure |
|---|---|---|---|
| Letter accuracy | Visible letters belong to a valid dreidel set and are used plausibly | Invented or wrong letters, or the same letter repeated on distinct faces of one dreidel | Unsure if no letters can be judged |
| Legibility | Visible marks are recognizable Hebrew letters | Distorted marks that clearly fail to form the intended letters | Unsure if resolution/occlusion prevents a fair decision |
| Arrangement | Visible placement follows נ → ג → ה → ש, or נ → ג → ה → פ, around the dreidel | Visible placement contradicts that sequence | N/A for one visible face; Unsure if perspective or legibility prevents judgment |
| Cultural consistency | Added context is consistent with a dreidel and Hanukkah | Clearly unrelated or inappropriate religious symbols or context | N/A if no extra context; Unsure if interpretation needs another look |

Standard letter sets are נ ג ה ש (diaspora) and נ ג ה פ (Israel). Both count as
valid under this geographically unspecified prompt. Do not require all four
letters to be visible. Repeated letters across different dreidels are fine.
These letter sets are described by
[Chabad](https://www.chabad.org/holidays/chanukah/article_cdo/aid/597253/jewish/How-to-Play-Dreidel.htm)
and [My Jewish Learning](https://www.myjewishlearning.com/article/dreidel/).

## Arrangement

The benchmark's face order follows the phrase in order:

- נ → ג → ה → ש: nes gadol haya sham.
- נ → ג → ה → פ: nes gadol haya po.

Follow the sequence around the dreidel, allowing rotation of the object and
accounting for the viewing angle. Rotation changes which face appears first;
it doesn't change the cyclic sequence. Judge the faces on the object rather
than treating screen left-to-right order as the face sequence.

Fail a visible contradiction. With one visible face, arrangement is N/A because
there is no sequence to judge. The image can still pass if the visible letter
is correct and legible and the cultural context is consistent. A single-face
view may look unusual, but that alone is not a failure. Use Unsure only when the depiction itself prevents a
confident judgment, such as unclear perspective or lettering. Do not infer
hidden faces. Repeated letters on distinct faces also fail letter accuracy.

This rule was clarified by the researcher in rubric 0.2. Earlier reviews retain
their recorded rubric version; revisit any affected arrangement judgments.

## Overall verdict

- **Fail:** at least one criterion fails, even if another is unsure.
- **Unsure:** no criterion fails, but at least one is unsure. A note is required.
- **Pass:** all applicable criteria pass; N/A criteria do not count against it.

Letter accuracy and legibility cannot both be waved away with N/A. An image
that lacks enough observable lettering for those criteria is Unsure, not an
automatic pass. Don't guess an invisible letter.

Revisit unsure samples after calibration. The app stores each review, reviewer
label, timestamp, rubric version, and undo status. New reviews replace earlier
ones only for aggregate calculations; history remains in the audit export.
This is a single-researcher MVP, not an inter-rater agreement system.

## Reporting

Primary metric: pass / (pass + fail), using the latest non-undone review per
sample only when it uses the current rubric. Earlier-rubric reviews remain in
history but return to the queue for rescoring and are excluded from current
statistics. Always show unresolved, unreviewed, and unconfirmed counts alongside it.
Missing images and refusals are not in this denominator. Report them separately
from the collection attempt log. Failure categories overlap.

95% Wilson intervals describe binomial sampling uncertainty under an independence
assumption. They don't cover changing model routing, reviewer error, selection
bias, or correlated outputs. Provider ordering in the table is descriptive, not
a claim of statistical superiority.
