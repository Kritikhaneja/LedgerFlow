"""Automated analytical insights for reconciliation exceptions."""

import pandas as pd


SUGGESTIONS = {
    "amount_mismatch": "Review transaction amounts and check for partial payments or incorrect entries.",
    "currency_mismatch": "Verify currency codes and investigate possible currency conversion issues.",
    "date_mismatch": "Check settlement dates and bank processing delays.",
    "missing_bank": "Verify whether the ledger transaction was successfully processed by the bank.",
    "unexpected_bank": "Identify the source of the bank transaction and verify its ledger entry.",
    "duplicate_ledger": "Investigate duplicate transaction records in the internal ledger.",
    "duplicate_bank": "Check for duplicate bank statement entries.",
    "duplicate_both": "Review duplicate records on both sides before reconciliation.",
}


def generate_insights(cases: pd.DataFrame) -> dict:
    """Generate exception patterns, exposure and suggested actions."""

    if cases.empty:
        return {
            "total_exceptions": 0,
            "exception_breakdown": {},
            "financial_exposure_pence": 0,
            "high_priority_count": 0,
            "top_exception": None,
            "recommendations": [],
        }

    exceptions = cases[cases["status"] != "matched"].copy()

    if exceptions.empty:
        return {
            "total_exceptions": 0,
            "exception_breakdown": {},
            "financial_exposure_pence": 0,
            "high_priority_count": 0,
            "top_exception": None,
            "recommendations": [],
        }

    breakdown = (
        exceptions["status"]
        .value_counts()
        .to_dict()
    )

    exposure = (
        exceptions.loc[
            exceptions["status"] == "amount_mismatch",
            "amount_difference_pence",
        ]
        .abs()
        .sum()
    )

    exposure = int(exposure) if pd.notna(exposure) else 0

    high_priority = int(
        exceptions["priority"].eq("High").sum()
    )

    top_exception = max(
        breakdown,
        key=breakdown.get,
    )

    recommendations = [
        {
            "exception_type": status,
            "count": int(count),
            "suggestion": SUGGESTIONS.get(
                status,
                "Review this exception manually.",
            ),
        }
        for status, count in breakdown.items()
    ]

    return {
        "total_exceptions": len(exceptions),
        "exception_breakdown": breakdown,
        "financial_exposure_pence": exposure,
        "high_priority_count": high_priority,
        "top_exception": top_exception,
        "recommendations": recommendations,
    }