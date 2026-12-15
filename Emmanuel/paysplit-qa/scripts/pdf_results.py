"""Results, defects and open questions for the project guide (updated after each run)."""

RESULTS_INTRO = [
    ("p", "All 105 tests have run against the live dev environment: <b>99 passed, 6 expected failures</b> (the four logged defects, some reproduced at several stages) and <b>0 unexpected failures</b>. Latest result per suite:"),
]

# Suite, outcome counts, notes
RESULTS_TABLE = [
    ["Suite", "Result", "Notes"],
    ["Money split (10)", "10 passed", "Brief's scenarios A and B reconcile exactly; skip-not-partial, percentage "
     "base, priority tie-break, rounding and paused rules all behave as the PRD says"],
    ["Duplicates and scheduling (15)", "13 passed, 2 xfailed", "Parallel Run Now and parallel wallet moves move money once; "
     "overdraw and invalid amounts refused; threshold exact at 50%. Two defects reproduced (PS-BUG-001, -003)"],
    ["Split-rule validation (30)", "29 passed, 1 xfailed", "Invalid values, priorities and destinations refused for the right "
     "reason; one rule per wallet holds, including via PATCH. One minor defect (PS-BUG-004)"],
    ["Access control (24)", "24 passed", "No cross-user read or write on any of 10 routes; customers blocked "
     "from admin; forged and unsigned tokens refused; balance cannot be injected"],
    ["Authentication and sessions (12)", "12 passed", "Logout and password change revoke tokens; code locks "
     "after 5 tries; weak passwords refused; no account enumeration; reset needs the code"],
    ["KYC gating (9)", "6 passed, 3 xfailed", "Money blocked at all three pre-approval stages. Draft rules "
     "also blocked (PS-BUG-002, reproduced at each stage)"],
    ["Admin (5)", "5 passed", "Admin cannot act as a customer; BVN masked; admin and customer balances agree"],
]

RUN_FINDINGS = [
    ("h2", "How failures were triaged"),
    ("p", "Not every red result is a product bug. Each failure in the first runs was classified:"),
    ("table", [
        ["Failure", "Cause", "Action"],
        ["Most setups errored with 429 on mail.tm", "Inbox service rate limit (environment)",
         "Back-off and retry in the mailbox helper; 2 workers"],
        ["One setup hit 429 from PaySplit", "PaySplit's own rate limiter on a shared server (environment)",
         "Retry with back-off in the API client during setup"],
        ["Equal-priority test refused its rules", "Test wrong: PaySplit refuses rules that add up to more than "
         "the expected salary (a sensible design)", "Test data corrected; new test documents the cap"],
        ["8 validation tests failed together", "Test wrong: one shared user kept every rule, so the salary cap "
         "was reached and later rules were refused", "Rules now deleted after each test; rejections must give "
         "the right reason"],
        ["Fixed amount of 1 kobo refused", "Test wrong: the minimum is ₦1.00 (100 kobo)", "Boundary moved to 99 / 100"],
        ["17 errors: getaddrinfo failed", "This computer lost its internet connection during an overnight "
         "run (environment)", "Re-ran the two affected suites once the connection was back"],
        ["Run Now, second salary, draft rule, both IDs", "Product defects", "Logged as PS-BUG-001 to -004"],
    ], [52, 70, 52]),
    ("callout", "<b>Lesson recorded.</b> Fixing the isolation problem exposed PS-BUG-004: that test had "
                "been passing for the wrong reason (the salary cap refused it, not the validation). "
                "Rejection tests now also check the reason code, so a test cannot pass by accident."),
    ("h2", "What is working well"),
    ("bullets", [
        "Splitting a fresh salary is correct to the kobo, including skips, remainders and rounding.",
        "Concurrency: 5 simultaneous Run Now or wallet-move requests never moved money twice.",
        "Verification gating, cross-user access control, admin separation and session handling all held.",
    ]),
]

BUGS = [
    ("table", [
        ["ID", "Defect", "Severity / priority", "Requirement"],
        ["PS-BUG-001", "Run Now splits an already-split salary again. After the automatic split of ₦600,000, "
         "Run Now re-applied every rule to the ₦190,000 remainder: Mum's ₦100,000 rule paid ₦200,000 from one "
         "salary. Percentages were also taken from the remainder, not the salary.",
         "S1 Critical / P1", "FR-18, FR-28, FR-15"],
        ["PS-BUG-003", "A second qualifying salary credit in the same month triggers a second automatic split, "
         "so every rule pays twice in one pay cycle.", "S2 Major / P1", "FR-18, FR-28"],
        ["PS-BUG-002", "Draft (paused) split rules cannot be saved before KYC approval (403), although the PRD "
         "allows draft rules during onboarding. There is also no Draft status.", "S3 Minor / P2", "FR-06, FR-17"],
        ["PS-BUG-004", "A rule sent with both a walletId and a non-existent beneficiaryId is accepted; the extra "
         "destination is silently ignored.", "S3 Minor / P3", "FR-14"],
    ], [22, 92, 30, 30]),
    ("p", "Full reports with steps, expected and actual results and evidence: paysplit-qa/docs/bugs/."),
    ("h2", "Requirement gaps seen in the API (to confirm in the UI on Day 2)"),
    ("bullets", [
        "No PDF statements or receipt downloads, only a CSV export (FR-22, FR-23).",
        "No admin-initiated salary pay-in endpoint (FR-32); the user-side simulated credit is used instead.",
        "No admin forgot-password endpoints (FR-29, FR-33).",
        "Priority range is 1–100 in the API but 1–10 in the PRD (FR-15).",
    ]),
    ("callout", "<b>Verdict so far: No-go.</b> PS-BUG-001 is an open Critical defect: a routine user action "
                "pays destinations twice from one salary. Under the strategy's exit rules, any open Critical "
                "defect means No-go. The final verdict comes on Day 3, after the remaining areas are tested."),
]

OPEN_QUESTIONS = [
    ["#", "Question", "Status"],
    ["Q1", "How can tests read email codes?", "Answered by us: disposable mail.tm inboxes"],
    ["Q2", "Which BVN / selfie pass KYC in dev?", "Answered by us: BVN 22222222222, any JPG"],
    ["Q3", "Percentages: original salary (PRD) or current balance (API)?", "Open; see PS-BUG-001"],
    ["Q4", "Priority range 1–10 (PRD) or 1–100 (API)?", "Open"],
    ["Q5", "Is the admin test pay-in (FR-32) in this build?", "Open; not in the API"],
    ["Q6", "Is \"credit of at least 50% of expected salary\" the agreed salary rule?", "Open; see PS-BUG-003"],
    ["Q7", "Which transaction limits and fees apply?", "Open; none documented"],
    ["Q8", "Are PDF statements and receipts expected in this build?", "Open"],
    ["Q9", "Which bank account resolves as a beneficiary in dev?", "Open; blocks transfer tests"],
]
