# LedgerFlow — Technical & Business Overview

## 1. Business Problem

Finance and treasury teams need to verify whether expected transactions in an internal ledger match the transactions appearing in bank statements. Differences can indicate missing entries, incorrect amounts, currency mismatches, delayed postings, or duplicate transactions.

LedgerFlow is a financial reconciliation and dispute management prototype that extends an existing open-source reconciliation project. It automates transaction matching, identifies discrepancies, supports structured dispute investigation, stores supporting evidence, and maintains an audit history.

All bundled transaction data is synthetic. This project is an educational demonstrator, not production banking software.

## 2. Technology Stack

- **Python:** Core application logic and business rules.
- **Pandas:** Data processing, validation, reconciliation, and analytics.
- **MySQL:** Persistent storage for reconciliation history, disputes, evidence metadata, and audit logs.
- **Streamlit:** Interactive dashboard and investigation interface.
- **Plotly:** Financial and reconciliation visualizations.
- **Pytest:** Automated testing.

## 3. Core Architecture

### Reconciliation Engine

The reconciliation engine compares internal ledger records against bank statement records using transaction IDs.

It identifies:
- Matched transactions.
- Missing bank entries.
- Unexpected bank entries.
- Amount mismatches.
- Currency mismatches.
- Date or posting delays.
- Duplicate transaction IDs.

Duplicate IDs are isolated before matching to prevent accidental many-to-many joins.

### Financial Data Handling

- Monetary amounts are represented using signed integer minor units.
- Currency is checked separately before comparing amounts.
- Configurable calendar-day posting tolerance is supported.
- Negative amounts preserve refund and reversal signs.
- Input validation checks required columns, dates, currency codes, and identifiers.

### Streamlit Dashboard

The dashboard provides:
- Reconciliation KPIs and summary metrics.
- Interactive Plotly charts.
- Exception investigation and filtering.
- CSV uploads and report exports.
- MySQL reconciliation history.
- Dispute management.
- Automated insights and counterparty analysis.

## 4. Dispute Management System

LedgerFlow extends basic exception review into a structured dispute workflow.

### Dispute Creation and Assignment

- Disputes can be opened from reconciliation exceptions.
- Analysts can be assigned to disputes.
- Dispute records are stored in MySQL.

### Dispute Lifecycle

Supported statuses include:

`OPEN → ASSIGNED → INVESTIGATING → AWAITING_EVIDENCE → RESOLVED / REJECTED → CLOSED`

Transitions are validated by backend business rules. Resolution and rejection require a resolution category and summary.

### Notes and Investigation History

Analysts can add notes to disputes. Status changes, assignments, and other supported actions are recorded in the audit history.

## 5. Evidence Management

The evidence module supports PDF, JPG, and PNG attachments.

- Maximum upload size: 5 MB.
- Basic file signature and type validation.
- UUID-based storage filenames.
- Evidence metadata stored in MySQL.
- Evidence deletion supported with an associated audit record.

Files are stored locally in `outputs/dispute_evidence/`. Basic validation does not replace antivirus scanning or production-grade document security.

## 6. Database Design

MySQL supports the reconciliation and dispute-management workflows.

The database includes:

- Reconciliation run and source-entry tables.
- Reconciliation case records.
- `analysts` — analyst information.
- `disputes` — dispute records and lifecycle status.
- `dispute_notes` — investigation notes.
- `dispute_evidence` — evidence metadata.
- `dispute_audit_logs` — recorded dispute actions.

Database transactions and row-level locking are used during dispute updates to help maintain consistency.

## 7. Automated Insights

The insights module generates rule-based summaries of reconciliation exceptions.

It includes:
- Total exception count.
- Exception-type breakdown.
- High-priority exception count.
- Amount-mismatch exposure.
- Suggested investigation actions.

These are rule-based analytical insights, not machine-learning predictions.

## 8. Counterparty Exception Analysis

The counterparty analysis module groups ledger transactions by counterparty and calculates:

- Total transactions.
- Exception count.
- Amount-mismatch count.
- Exception rate percentage.

Counterparties are ranked by exception rate and exception count.

This is reconciliation exception-frequency analysis, not a credit-risk prediction model. Unexpected bank-only entries cannot be attributed to ledger counterparties through this analysis.

## 9. Data Generation Methodology

`finrecon/generator.py` generates reproducible synthetic transactions across an approximately 90-day period.

The generated data includes fictional counterparties, negative-signed refunds, and deliberately injected reconciliation anomalies.

Using `--count 5000 --seed 42` produces reproducible demo datasets. The injected exception frequency should not be interpreted as a real-world banking error rate.

## 10. Analytical Controls

1. **Completeness:** Identify ledger-only and bank-only transaction IDs.
2. **Accuracy:** Compare amounts, currencies, and posting dates.
3. **Uniqueness:** Detect repeated transaction IDs.
4. **Coverage:** Calculate the unique-ledger-ID match rate.
5. **Investigation:** Support exception review and dispute handling.
6. **Auditability:** Record supported dispute actions in MySQL audit logs.

## 11. Engineering and Testing

- Modular Python code separating reconciliation, disputes, evidence, insights, and counterparty analysis.
- MySQL persistence with transactional updates.
- Input validation and controlled dispute lifecycle transitions.
- GitHub Actions for repeatable test execution.
- Pytest suite: 17 existing tests passed in the local test run.
- Git version control and GitHub repository hosting.

The existing 17 tests do not constitute dedicated coverage of every newly added dispute, evidence, and analytics feature.

## 12. Known Limitations and Production Gaps

- No authentication or verified user identity.
- No full role-based authorization system.
- Actor names supplied to backend functions are not independently authenticated.
- No antivirus or malware scanning for uploaded evidence.
- Evidence files are stored locally and are not suitable for distributed cloud deployment without storage changes.
- No foreign-exchange conversion or currency-scale handling.
- No one-to-many or partial-settlement matching.
- No business-day settlement calendars or cut-off logic.
- No tamper-proof or cryptographically immutable audit system.
- Counterparty analysis measures exception frequency, not actual credit risk.
- MySQL integration requires a configured database server.

## 13. Possible Interview Questions

**Why use an outer join?**

An outer join retains both ledger-only and bank-only transaction IDs, helping identify completeness gaps.

**How are duplicate transactions handled?**

Transaction IDs are grouped and duplicate records are isolated before matching to prevent false matches.

**Why use integer minor units for money?**

Integer arithmetic avoids floating-point precision errors when comparing monetary values.

**Why separate reconciliation status from dispute status?**

A reconciliation exception can be investigated and resolved as a dispute without automatically changing the original matching result.

**Why use MySQL?**

MySQL provides persistent relational storage, structured records, foreign-key relationships, transactions, and historical tracking.

**How is the dispute lifecycle controlled?**

Backend transition rules restrict which status changes are allowed. Resolution and rejection also require resolution details.

**What is the purpose of the audit log?**

It provides a history of supported dispute actions, helping analysts trace changes during an investigation.

**Are automated insights AI-based?**

No. They are rule-based analytical summaries generated from reconciliation data.

**What would you improve for a production financial platform?**

Authentication, role-based authorization, secure evidence storage, malware scanning, immutable audit controls, business-day settlement logic, partial-payment matching, and dedicated automated tests for all dispute workflows.

## 14. Open-Source Attribution

LedgerFlow extends the original open-source financial reconciliation project. The original MIT license and copyright notice are retained in the repository. See `LICENSE` for details.