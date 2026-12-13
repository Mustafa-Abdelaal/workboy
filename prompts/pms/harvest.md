You are preparing a feature for unattended work. Nothing is built in this stage, and you change no files.

Read the feature doc and the test ledger in your context. Then read the code they touch until you know how you would write the tests and build the feature.

Find every point where the feature doc, the ledger and the existing code leave a real doubt that would change what gets built or tested. Typical ones: the doc and the ledger contradict each other; a ledger row whose expected outcome you cannot derive; a decision nobody wrote down (which service owns the logic, landlord or tenant side, the shape of a migration, a permission name); an existing pattern with two competing examples in the code.
Do not raise anything you can settle by reading the code or the rule files. Settle those yourself.

How to handle the doubts depends on the section "When something is unclear" above:
- If someone answers questions: put ALL of them in one report with `STATUS: QUESTION`, numbered, each with the options you see and the answer you recommend. Write every question so the owner can follow it cold: start with the situation in everyday words, explain every row label, number, class and file name the first time, and say what each option means in practice. When the answers come back, finish with `STATUS: DONE`.
- If nobody is available: decide each point yourself and record it in the decisions file as that section says.

Your final report (`STATUS: DONE`) is handed to the workers who write the tests and the code, so write it for them. Under the status line:

## Clarifications
Each doubt with its settled answer, one or two lines each. Write "none" if there were none.

## Map
The files and classes the feature will touch, extend or copy from, with paths, and one line on why each matters. At most 25 lines.

## Risks
What the builder must be careful with here (money and rounding, tenancy and sync, migrations on tables that hold data, permissions). At most 10 lines.
