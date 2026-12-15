  
**TALENT NATION · PAYSPLIT ASSESSMENT · ROLE BRIEF**

**QA Engineer & Tester**

**Test PaySplit for correctness, security and robustness**

Timebox: 3 days

Read alongside the PaySplit Project Scope. Version 0.1 (Draft).

# **1\. Project description**

PaySplit is a fintech app that automatically routes a user's incoming salary into multiple destinations — savings and transfers to other people — based on rules the user defines, executed automatically every pay cycle. It verifies users (KYC) and moves money on their behalf, on web and mobile.

**Example.** A user earns 600,000 monthly and sets rules: 10% to one destination, 100,000 to their mother, 50,000 to their brother, and save 200,000. Each pay cycle PaySplit splits the income and sends each amount automatically.

**Your mandate.** Act as QA for PaySplit. Using the reference app and API we provide, design and run a test effort that establishes whether PaySplit is correct, secure and robust — a test strategy, test cases, automated tests, and clear bug reports with a quality verdict.

**Important.** The reference build may contain deliberate defects; part of the task is to find them. We give you the product and its expected behavior, not a list of its bugs.

# **2\. Supporting materials provided**

| Material | What it is / how to use it |
| :---- | :---- |
| **Reference app & API** | A hosted PaySplit web app \- [https\://paysplit-dev-fe-14573850302.europe-west1.run.app/](https://paysplit-dev-fe-14573850302.europe-west1.run.app/)A hosted PaySplit admin web app[https\://paysplit-admin-fe-dev-14573850302.europe-west2.run.app/login](https://paysplit-admin-fe-dev-14573850302.europe-west2.run.app/login)  admin@ps.com Secure@123 Mobile apk link: [https\://drive.google.com/drive/folders/1N4-KkeDTTkQLKNFhVnR4tY0vvDpm63B\_?usp=sharing](https://drive.google.com/drive/folders/1N4-KkeDTTkQLKNFhVnR4tY0vvDpm63B_?usp=sharing)   |
| **Hosted Swagger Doc** | [https\://paysplit-be-dev-14573850302.europe-west1.run.app/docs](https://paysplit-be-dev-14573850302.europe-west1.run.app/docs)  |
| **Project Scope** | [https\://docs.google.com/document/u/5/d/1q6TDxvXVgaL7TXoS0pa1--2LTcRIdUVRk9yKwuHOMUs/copy](https://docs.google.com/document/u/5/d/1q6TDxvXVgaL7TXoS0pa1--2LTcRIdUVRk9yKwuHOMUs/copy)  |
| **Product Requirement Document** | [https\://docs.google.com/document/d/1UsvaidInrOr8-MqEGXFQdBpvZoyL9EnBXORd4yPBlQM/copy](https://docs.google.com/document/d/1UsvaidInrOr8-MqEGXFQdBpvZoyL9EnBXORd4yPBlQM/copy) |

# **3\. What is expected**

Plan and execute a focused, risk-based test effort for PaySplit. At minimum it should include:

## **The test effort**

* A test strategy: scope, the main risks, your approach, environments, and entry/exit criteria.

* Test cases covering the core flows functionally, plus negative, boundary and edge cases.

* Prioritization by risk — for a money product, correctness and security first.

* Automated tests (API and/or UI) that actually run, for the highest-value checks.

* Bug reports with clear steps to reproduce, expected vs actual behavior, and a severity and priority.

* A concise test summary: what was covered, what failed, and a quality assessment / go–no-go view.

## **Give particular attention to**

* Money correctness: amounts always reconcile, rounding and remainders behave, and nothing is lost or created.

* Split rules: over-allocation of income, zero/negative values, percentages that exceed 100%, and insufficient funds.

* Transfers: behavior on retries and failures — are duplicates or double-payments possible?

* Scheduling: the automatic split running twice, or not at all, for a pay cycle.

* Verification gating: can an unverified user disburse? Are limits enforced?

* Security and access: authentication, authorization (can a user act on another's data?), and input validation.

## **Qualities that matter**

* Coverage is thoughtful and risk-driven, not a flat checklist; the most important risks get the most attention.

* Edge and negative cases are strong — this is where real defects hide.

* Automated tests are meaningful and reliable (no flakiness-by-design).

* Bug reports are precise, reproducible, and correctly triaged by severity and priority.

## **Deliverables**

* A test plan / strategy document.

* A test-case set (any clear format).

* An automated test repository that runs.

* Bug reports and a test summary report with your quality verdict.

* **A tool-choice writeup:** the testing tools and frameworks you used, and why.

**Timebox.** You have three days. Prefer deep, risk-focused coverage of the critical areas over broad but shallow testing.