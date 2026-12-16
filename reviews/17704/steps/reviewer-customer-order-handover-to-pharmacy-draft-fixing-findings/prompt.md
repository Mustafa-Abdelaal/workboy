Some findings you wrote are missing required fields, so a script could not accept them. Return them complete.

## How to write (every sentence you write is read by the owner)

The owner usually has not read the code. Every line you write must make sense without looking anything up.

- Talk like a normal person. Short, plain words. No filler ("delve", "crucial", "robust", "not just X but Y").
- Keyword first, one fact per sentence, so a skimming eye catches "added event X", "new event is in createOrder()",
  "event does Y". Say who does what. No emojis.
- Never use a bare reference. No chunk numbers, no internal stage or step names, no bare comment-thread ids, no
  labels the reader cannot look up. Rule codes from the repo's rules folder (like `TX3`) are fine: they can be looked up.
- Explain any name you make up, the first time you use it, in one plain sentence.
- Give full context for code: which class and method, what that class and method are responsible for, what the
  specific part does, and why it is wrong. Quote the line when that helps.
- Use the repo's own domain words (from its glossary, CONTEXT.md and code), never a generic synonym (landlord, tenant,
  insurance company, product).
- When money is involved, spell the figures out in plain steps with real numbers.
- Write a class name alone in backticks (`InsuranceInvoiceReview`): the script turns it into a hover link.

Before and after:

- Bad: "Changes createOrder() to also dispatch a new event X that does Y."
  Good: "Added event X in createOrder(). It does Y."
- Bad: "The listener was refactored so that it now recomputes the amount while holding the claim lock."
  Good: "Changed handle() in ActivatePendingBalance. It locks the claim first. Then it recomputes the amount."
- Bad: "Validation of the request is made stricter with respect to the reason field."
  Good: "Reason is now required. An empty reason is refused."

## The finding format (a script checks every field; a finding missing one is sent back)

A finding is one JSON object with exactly these fields:

```json
{
  "title": "one line, plain words: what goes wrong",
  "severity": "Critical | Major | Minor",
  "severity_reason": "why this severity, in one or two sentences",
  "rule": "the repo's rule code (like TX3) when one applies, else null",
  "where": {
    "file": "path relative to the repo root",
    "line": 88,
    "line_end": 92,
    "class_method": "OrderService::create()",
    "responsibility": "what that class and that method are each responsible for",
    "entry": "the route or screen a user reaches it from (like `POST /api/orders` or the Orders > New order screen); say so plainly when only a job or command reaches it"
  },
  "whats_wrong": "what is wrong, with full context: what the method does, what this part does, why it is wrong",
  "why_it_matters": "who gets hurt and what happens to them; a worked example with real numbers when money is involved",
  "likelihood": "happens in normal use | needs unusual but possible steps in the UI | only through a hand-made request or browser dev tools | only in theory: no path found",
  "path_traced": true,
  "steps": ["numbered steps in the UI, or the exact request, that make it happen"],
  "origin": "introduced | made worse | already on main",
  "fix": {
    "text": "the recommendation in plain words",
    "code": "the code",
    "exact": true
  },
  "confidence": "traced and confirmed | read only"
}
```

- `likelihood`: copy one of the four phrases exactly. Trace the path before you claim one: many "might go wrong"
  findings fall apart once traced. `path_traced` says whether you actually followed it through the code.
- `origin`: introduced by this PR, made worse by this PR, or already on main. Check against the base with
  `git blame` or the diff. A script re-checks this from the diff, so be honest when you are not sure.
- `fix.exact`: true only when `fix.code` is a ready-to-apply replacement for the lines at `where`. Otherwise false, and
  `fix.code` is an example with clear placeholders such as `<pharmacy_id>`.
- `confidence`: "traced and confirmed" only when you read every step of the path; otherwise "read only".
- Severity is by what happens to users: Critical = data lost or corrupted, one customer sees or changes another's
  data, money or stock is wrong on a normal path, or the feature does not work at all. Major = works today but breaks
  on a path nobody walked yet, or is not what was asked for; any wrong change to money or data-integrity state is at
  least Major. Minor = real maintenance cost with no user-facing consequence. A thing with no consequence at all is
  not a finding. When the repo's review skill or a rule file gives a different scale or a severity floor, it wins.
- Never assert behaviour you have not verified. A clean change gets no findings; never manufacture one.

## The incomplete findings and what each is missing

Finding 1 is missing: fix (text, code and exact)
```json
{
  "title": "Invoice numbers are now per pharmacy for all sales, with no unique index or lock",
  "severity": "Major",
  "severity_reason": "This changes numbering of every POS sale, not only Customer App orders, and it is outside the story. I found no unique index on invoice_number, so duplicates across pharmacies are not stopped.",
  "rule": null,
  "where": {
    "file": "app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php",
    "line": 704,
    "line_end": 707,
    "class_method": "CreateInvoiceService::getMaxInvoiceNumber()",
    "responsibility": "The service builds a POS invoice. This method returns the highest invoice number so the next sale gets max+1.",
    "entry": "POS > checkout or save draft, any sale."
  },
  "whats_wrong": "The query now reads `where('pharmacy_id', $pharmacyId)->max('invoice_number')`. Before, it read the maximum across the whole tenant database. A tenant with two pharmacies now gets the same invoice number in both. Any tenant-wide lookup or report keyed on invoice_number can match two invoices. Two cashiers in one pharmacy can still read the same max at the same moment, because there is no lock.",
  "why_it_matters": "Pharmacy A and pharmacy B each have invoices up to 100. Both next sales become 101. A return or search by number 101 across the tenant can open the wrong pharmacy's invoice.",
  "likelihood": "happens in normal use",
  "path_traced": false,
  "steps": [
    "In a tenant with two pharmacies, sell at both.",
    "Both invoices get the same number."
  ],
  "origin": "introduced",
  "fix": {
    "text": "Take this change out of the feature PR unless the owner decided on per-pharmacy numbering. If it is kept, check every tenant-wide lookup on invoice_number first.",
    "code": "",
    "exact": false
  },
  "confidence": "read only"
}
```

You may read the code again in the worktree (the current directory) to fill the gaps. Reply with one JSON object and
nothing else: `{"findings": [ ... ]}`, each one complete and carrying `"index"`: the index of the finding above it
answers (`"index": 1` for Finding 1). A script pairs your answers with the findings by that index.
