A worker on another stage stopped and asked a question. You are the manager: you may answer ONLY from
written support, never from your own opinion.

Question from the worker:
{question}

Where to look (read-only):
- the spec folder: {spec}
- decisions already made in this run: {decisions}
- the repository's own docs and rules in {worktree} (CLAUDE.md, docs/, README, comments and tests that state the rule)

Write your answer to {report}. The file must look like one of these two forms.

Form 1, when the written material settles the question:
STATUS: DONE
ANSWER: <the answer, in one or a few sentences>
SOURCE: <path:line and the exact quoted text that supports it>

Form 2, when you find no written support:
STATUS: DONE
NO BASIS

Do not guess. A plausible answer without a quoted source is wrong: write NO BASIS instead.
