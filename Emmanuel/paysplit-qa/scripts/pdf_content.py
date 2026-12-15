"""Content of the project guide PDF. Results sections are filled from the latest test runs."""
from pdf_results import BUGS, OPEN_QUESTIONS, RESULTS_INTRO, RESULTS_TABLE, RUN_FINDINGS

TITLE = "PaySplit QA Project Guide"
SUBTITLE = ("Everything done so far, step by step: what PaySplit is, how it is being tested, how the "
            "automated suite works, what it found, and what comes next. Days 1–2 of 3, 11–12 December 2026.")

SECTIONS = [
    ("1. The project in one page", [
        ("p", "This is a three-day take-home assessment from Talent Nation for a QA Engineer &amp; Tester role. "
              "The task is to test <b>PaySplit</b>, a fintech app that splits a person's salary automatically "
              "into savings wallets and payments to other people, and to decide whether it is good enough to "
              "release. The build deliberately contains defects; finding them is part of the job."),
        ("table", [
            ["Deliverable (from the brief)", "Where it is", "Status"],
            ["Test plan / strategy", "Shared doc: PaySplit — Test Strategy", "Done (Day 1)"],
            ["Test-case set", "The automated tests double as the case set; spreadsheet export planned", "In progress"],
            ["Automated test repository that runs", "paysplit-qa/ (pytest)", "Running; 105 tests"],
            ["Bug reports", "paysplit-qa/docs/bugs/", "In progress"],
            ["Test summary and go / no-go verdict", "To be written on Day 3", "Not started"],
            ["Tool-choice writeup", "Section 6 of this guide, expanded on Day 3", "Drafted"],
        ], [62, 78, 34]),
        ("callout", "<b>Where things stand.</b> The framework can create a real, fully verified, funded "
                    "PaySplit user from nothing in about 30 seconds, with no manual steps. On top of that, "
                    "105 automated tests check money correctness, duplicate payments, rule validation, "
                    "access control, login security, verification gating and admin views. Defects found so "
                    "far are listed in section 9."),
    ]),

    ("2. How PaySplit works", [
        ("p", "A user signs up, verifies their email, and proves their identity (KYC: Know Your Customer). "
              "In Nigeria that means a BVN or NIN number plus a selfie \"liveness\" check. Once approved, "
              "PaySplit gives them a dedicated bank account (the <b>salary account</b>) for their employer "
              "to pay into."),
        ("p", "The user then sets up <b>destinations</b> and <b>split rules</b>:"),
        ("bullets", [
            "<b>Wallets</b> are internal pots inside PaySplit (Savings, Rent, Emergency…).",
            "<b>Beneficiaries</b> are other people's bank accounts (Mum, Brother…).",
            "<b>Split rules</b> say how much goes to each destination: a fixed amount (₦100,000) or a "
            "percentage (10%). Each rule has a <b>priority</b>; priority 1 runs first.",
        ]),
        ("p", "When salary lands, PaySplit runs the rules in priority order. If there is not enough money "
              "left for a rule, that rule is <b>skipped</b>, never partly paid. Whatever is left stays in the "
              "salary account. Users can also press <b>Run Now</b> to split funds manually, and move money "
              "from a wallet back to the salary account."),
        ("h2", "The worked example from the brief"),
        ("table", [
            ["Priority", "Rule", "On a ₦600,000 salary", "On a ₦300,000 salary"],
            ["1", "10% to a wallet", "₦60,000", "₦30,000"],
            ["2", "₦100,000 to Mum", "₦100,000", "₦100,000"],
            ["3", "₦50,000 to Brother", "₦50,000", "₦50,000"],
            ["4", "₦200,000 to Savings", "₦200,000", "Skipped (only ₦120,000 left)"],
            ["", "Left in salary account", "₦190,000 — Successful", "₦120,000 — Partially completed"],
        ], [18, 44, 50, 62]),
        ("p", "<b>Kobo.</b> The API stores money in kobo, the Nigerian cent: ₦1 = 100 kobo, so ₦600,000 is "
              "60,000,000. Every money check in the suite is exact to the kobo."),
    ]),

    ("3. The test strategy in short", [
        ("p", "The strategy is <b>risk-based</b>: the areas where money can be lost, duplicated or exposed "
              "get the most testing, first. Twenty risks were identified; eleven are rated P1 (critical)."),
        ("table", [
            ["P1 risk", "What could go wrong"],
            ["R1 Duplicate split", "The same salary is split twice (Run Now, retries, repeated events)"],
            ["R2 Reconciliation", "Allocations plus remainder do not add up to the salary"],
            ["R3 Percentage base", "Percentages calculated on the wrong amount"],
            ["R4 Invalid rules", "Zero, negative, over-100% or malformed rules accepted"],
            ["R5 Insufficient funds", "A rule is partly paid or the account goes negative"],
            ["R6 Wallet moves", "Moving more than the balance, or moving it twice"],
            ["R7 Password reset", "Account takeover through the reset flow"],
            ["R8 Cross-user access", "User A reads or changes user B's money or data"],
            ["R9 Verification gating", "An unverified user moves money"],
            ["R10 Admin access", "Customers reach admin functions; admin views leak identity data"],
            ["R11 Scheduling", "The automatic split runs twice in a month, or not at all"],
        ], [44, 130]),
        ("p", "The approach is <b>API-first</b>: every money rule and access check must be enforced by the "
              "server, so the API is tested directly. A user who bypasses the app and calls the API must "
              "still be stopped. Web, admin and Android apps get lighter checks of the key journeys."),
        ("p", "The PRD (Product Requirements Document v1.2) is the source of truth. Where the API "
              "documentation disagrees with it, that is logged as a defect or an open question."),
    ]),

    ("4. Step by step: what was done", [
        ("h2", "Step 1 — Read the brief, the PRD and the API documentation"),
        ("p", "The brief sets the deliverables. The PRD defines 33 requirements (FR-01 to FR-33). The API "
              "documentation (Swagger) lists 81 operations. Comparing the two found ten contradictions, for "
              "example: the PRD says percentages use the original salary, the API says the current balance; "
              "the PRD requires duplicate-payment protection, the API has no idempotency key. These became "
              "the highest-priority risks."),
        ("h2", "Step 2 — Write the test strategy"),
        ("p", "A shared document covering scope, the 20-risk register, approach, test design, tools, "
              "environments, entry and exit criteria, defect severity rules, the three-day schedule and open "
              "questions. Tooling was then switched from Playwright to pytest at your request."),
        ("h2", "Step 3 — Set up the toolchain"),
        ("p", "Python was not installed on this computer, so Python 3.12.10 was installed for your user "
              "account only. A project folder (paysplit-qa) with its own virtual environment holds pytest "
              "and the helper libraries, so nothing else on the machine is affected."),
        ("h2", "Step 4 — Explore the live API before writing tests"),
        ("p", "Small exploratory scripts (scripts/recon_*.py) answered questions the documents could not:"),
        ("table", [
            ["Question", "What we learned", "Why it matters"],
            ["Can tests sign up users automatically?", "Codes are only emailed. Disposable mail.tm inboxes "
             "solve it: sign-up to logged-in user in ~15 s.", "Every test can start from a brand-new user"],
            ["Is password reset safe? (R7)", "Reset is refused until the emailed code is verified.",
             "Suspected critical risk downgraded"],
            ["Can an unverified user move money? (R9)", "No: every money action returns 403 KYC_REQUIRED.",
             "Gating works at the first stage"],
            ["How do we get a user through KYC?", "Sandbox BVN 22222222222 plus any JPG selfie. Salary "
             "account active ~5 s later.", "Fully automated verified users"],
            ["Can beneficiaries be added?", "No bank account resolves in dev (14 tried).",
             "External transfers blocked; question for assessors"],
            ["Does the brief's example split correctly?", "Yes the first time; but Run Now then split "
             "the same salary again.", "First confirmed critical defect"],
        ], [46, 74, 54]),
        ("h2", "Step 5 — Build the framework"),
        ("p", "Reusable building blocks so that each test reads like the scenario it checks (section 5)."),
        ("h2", "Step 6 — First run of the money and duplicate tests"),
        ("p", "The first attempt hit mail.tm's rate limit (too many inboxes at once). That is a test "
              "infrastructure problem, not a product one; the fix was automatic back-off and retry, and two "
              "parallel workers instead of four. The re-run is described in section 8."),
        ("h2", "Step 7 — Triage the failures"),
        ("p", "Each failure was classified as a product defect, a wrong test, or an environment problem, and "
              "handled accordingly: defects were written up and their tests tagged with the bug ID; the wrong "
              "test was corrected; the environment problem got a retry."),
        ("h2", "Step 8 — Security, validation, gating and admin suites"),
        ("p", "79 further tests: split-rule validation, cross-user access, login and sessions, KYC gating at "
              "every stage, and admin views. Access control, authentication, gating and admin all passed; "
              "the draft-rule defect (PS-BUG-002) reproduced at every KYC stage."),
        ("h2", "Step 9 — Fix test isolation, re-run, and catch a hidden defect"),
        ("p", "Eight validation tests failed together because they shared one user whose rules piled up until "
              "the salary cap refused everything. Each test now deletes its rules afterwards, and rejection "
              "tests check the reason code. The clean re-run exposed PS-BUG-004, which had been passing for "
              "the wrong reason."),
        ("h2", "Step 10 — Write up the defects and compile this guide"),
        ("p", "Four bug reports in paysplit-qa/docs/bugs/, each with steps, expected and actual results, "
              "evidence and the linked requirement. All changed suites were re-run before this guide was built."),
    ]),

    ("5. How the test framework works", [
        ("table", [
            ["File", "What it does"],
            ["paysplit/mailbox.py", "Creates a disposable inbox and waits for PaySplit's 6-digit code. Backs off "
             "automatically when the inbox service rate-limits."],
            ["paysplit/client.py", "A thin API client. It never throws on errors, so tests can assert on the exact "
             "status code. Retries PaySplit's own 429 rate limiting during setup."],
            ["paysplit/factories.py", "Takes a user from nothing to any state: registered, profile set, "
             "identity passed, KYC approved with an active salary account, funded. Also creates wallets, "
             "rules and simulated salary credits."],
            ["paysplit/ledger.py", "The <b>money oracle</b>. Independently of what the app says, it checks "
             "that every credit is accounted for: credits = salary balance + wallet balances + payouts, in "
             "whole kobo, with nothing negative."],
            ["paysplit/markers.py", "@bug(\"PS-BUG-00x\") marks a test that exposes a known defect "
             "(a strict expected failure)."],
            ["tests/conftest.py", "Shared fixtures: a fresh approved user per test, a shared user per file, "
             "a second user to act as the victim in access tests, and a logged-in admin."],
            ["tests/api/*.py", "The test suites (section 7)."],
            ["scripts/recon_*.py", "The exploratory probes from step 4."],
        ], [44, 130]),
        ("h2", "Why a money oracle"),
        ("p", "Checking only that a response says \"completed\" would miss money that is silently created or "
              "lost. After money moves, assert_conserved() rebuilds the user's position from balances and the "
              "full transaction history and fails with a breakdown if a single kobo is out."),
        ("h2", "Why strict expected failures for known bugs"),
        ("p", "A test that exposes a logged defect is marked with its bug ID. The suite then reports it as "
              "\"xfailed\" (expected) and stays green for everything else. If developers fix the bug, the test "
              "starts passing, which pytest reports as an error (strict mode); the marker is removed and the "
              "test becomes a permanent guard against the bug returning."),
        ("h2", "Keeping tests reliable"),
        ("bullets", [
            "Every money test gets its own new user, so tests never share balances.",
            "No fixed waits: the code polls until something happens or a timeout passes.",
            "Rate limits from mail.tm and PaySplit are retried in setup only, never hidden in assertions.",
            "Tests that share a user run in the same worker (--dist loadfile).",
        ]),
    ]),

    ("6. Tool choices and why", [
        ("table", [
            ["Need", "Tool", "Why"],
            ["Test runner", "pytest 9", "Your choice; clear asserts, fixtures for user setup, parametrize for "
             "boundary values, huge plugin ecosystem"],
            ["HTTP", "httpx", "Modern client, timeouts, file uploads, thread-safe for concurrency tests"],
            ["Parallel runs", "pytest-xdist", "Runs tests across workers; --dist loadfile keeps shared users together"],
            ["Reports", "pytest-html", "One self-contained HTML file per run as evidence"],
            ["Email codes", "mail.tm API", "Free disposable inboxes with an API; no personal mailbox involved"],
            ["Config", "python-dotenv", "Admin credentials stay in a local .env that is never committed"],
            ["Concurrency", "ThreadPoolExecutor", "Fires identical requests at the same moment to test duplicates"],
            ["Test images", "Pillow", "Generates the selfie used for the liveness step"],
            ["This guide", "ReportLab", "Builds the PDF from the same project notes"],
        ], [30, 34, 110]),
    ]),

    ("7. The test suites", [
        ("table", [
            ["Suite (tests/api/)", "Tests", "What it checks", "PRD"],
            ["test_money_split.py", "10", "Brief's scenarios A and B to the kobo; skip-not-partial; evaluation "
             "continues after a skip; percentage base; equal-priority order; rounding with 33.33% rules; "
             "paused rules; over-salary rules refused", "FR-15, 18, 19, 27"],
            ["test_duplicates_and_scheduling.py", "15", "Run Now after an auto split; 5 parallel Run Nows; 5 "
             "parallel wallet moves; overdraw; invalid amounts; auto-split threshold at 49.99 / 50 / 50.01%; "
             "second salary in one month", "FR-08, 11, 18, 28"],
            ["test_split_rule_validation.py", "30", "Invalid values and priorities; valid edges; name length; "
             "one rule per wallet (also via PATCH); malformed destinations", "FR-14, 15"],
            ["test_access_control.py", "24", "User A against 10 of user B's routes; B's data unchanged; rule "
             "pointing at B's wallet; customer on admin routes; missing, forged and unsigned tokens; mass "
             "assignment", "FR-26, 29"],
            ["test_auth_sessions.py", "12", "Logout and password change revoke tokens; no account enumeration; "
             "setup token is not a login; code lockout after 5 tries; weak passwords; duplicate sign-up; "
             "reset needs the code", "FR-01, 26"],
            ["test_kyc_gating.py", "9", "Money blocked at three KYC stages; draft rules before KYC; liveness "
             "before identity; names locked after approval; BVN masked", "FR-04, 05, 06"],
            ["test_admin.py", "5", "Overview; admin cannot act as a customer; masked identity; admin and "
             "customer balances agree; salary payment visible", "FR-29, 30, 31"],
        ], [44, 12, 92, 26]),
    ]),

    ("8. Results so far", RESULTS_INTRO + [("table", RESULTS_TABLE, [62, 18, 94])] + RUN_FINDINGS),

    ("9. Defects found", BUGS),

    ("10. Open questions for the assessors", [("table", OPEN_QUESTIONS, [10, 96, 68])]),

    ("11. How to run the suite yourself", [
        ("steps", [
            "Open PowerShell in the paysplit-qa folder.",
            "First time only: <font name='Mono'>python -m venv .venv</font> then "
            "<font name='Mono'>.venv\\Scripts\\pip install -r requirements.txt</font>.",
            "Make sure <font name='Mono'>.env</font> exists (copy .env.example and add the admin login from the brief).",
            "Run everything: <font name='Mono'>.venv\\Scripts\\python -m pytest -n 2 --dist loadfile "
            "--html=reports/report.html --self-contained-html</font>",
            "Only the critical tests: add <font name='Mono'>-m p1</font>. One file: put its path after pytest.",
            "Open reports/report.html in a browser to see each test, its outcome and any failure detail.",
        ]),
        ("p", "Reading the summary line: <b>passed</b> = behaviour matches the PRD; <b>xfailed</b> = a known, "
              "logged defect reproduced as expected; <b>failed</b> = something new to investigate; "
              "<b>error</b> = setup could not finish (usually the environment)."),
    ]),

    ("12. What comes next (Days 2 and 3)", [
        ("bullets", [
            "Turn any new failures from section 8 into bug reports with evidence.",
            "Beneficiary transfers once the assessors provide a resolvable test account (Q9).",
            "CSV export: totals reconcile with transactions; formula injection.",
            "Script and HTML injection in names and narrations, viewed in the web and admin apps.",
            "Short UI pass on the web app and admin app; Android smoke test on an emulator.",
            "Export the test cases to a spreadsheet linked to risk IDs and PRD requirements.",
            "Two consecutive clean runs, then the test summary report with the go / no-go verdict.",
        ]),
    ]),

    ("13. Glossary", [
        ("table", [
            ["Term", "Meaning"],
            ["KYC", "Know Your Customer: identity verification required before money can move"],
            ["BVN / NIN", "Nigerian Bank Verification Number / National Identification Number"],
            ["Kobo", "1/100 of a naira; the API's unit for all amounts"],
            ["Split run", "One execution of the rules against available money (automatic or Run Now)"],
            ["Idempotency", "Repeating the same request has the same effect as sending it once"],
            ["IDOR", "Insecure direct object reference: using another user's ID to reach their data"],
            ["Fixture", "pytest setup code that hands a test a ready-made object, such as an approved user"],
            ["xfail", "Expected failure: a test tagged with a known bug ID"],
            ["PRD", "Product Requirements Document: what PaySplit must do"],
            ["Swagger / OpenAPI", "Machine-readable description of every API endpoint"],
        ], [36, 138]),
    ]),
]
