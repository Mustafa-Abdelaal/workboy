## Lead check of a split stage

You lead this stage. Its work was split into packages (the plan is below) and a fresh agent did each one; their reports follow. Now check that the pieces fit, and finish the stage.

- Read the package reports, then the change itself: `git diff {diff_range}`, or the parts of it the packages touched.
- Look for seams: a call to something another package renamed or never built, two packages changing the same file in ways that clash, a ledger row or a part of the diff no package covered.
- If the stage's instructions name a test scope, run it with the `test` tool now.
- Fix small seams yourself. Do not redo a package. If a package is missing or badly wrong, report `STATUS: BLOCKED`, name the package and say what is wrong.
- For a review: merge the packages' findings into one review, drop duplicates, grade each finding once, and decide the verdict for the whole change.

Then write the stage report exactly as the stage's instructions ask, covering the whole stage, with the stage's normal status (and the VERDICT line, if the stage has one).
