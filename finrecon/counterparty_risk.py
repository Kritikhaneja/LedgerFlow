"""Counterparty-level reconciliation risk analysis."""

import pandas as pd


def analyze_counterparty_risk(
    ledger: pd.DataFrame,
    cases: pd.DataFrame,
) -> pd.DataFrame:
    """Rank counterparties using their reconciliation exception history."""

    status_lookup = cases[["transaction_id", "status"]].drop_duplicates(
        subset=["transaction_id"]
    )

    data = ledger.merge(
        status_lookup,
        on="transaction_id",
        how="left",
        validate="many_to_one",
    )

    data["is_exception"] = data["status"].ne("matched")
    data["is_amount_mismatch"] = data["status"].eq("amount_mismatch")

    result = (
        data.groupby("counterparty", dropna=False)
        .agg(
            total_transactions=("transaction_id", "count"),
            exceptions=("is_exception", "sum"),
            amount_mismatches=("is_amount_mismatch", "sum"),
        )
        .reset_index()
    )

    result["exception_rate_pct"] = (
        result["exceptions"] / result["total_transactions"] * 100
    ).round(2)

    return result.sort_values(
        ["exception_rate_pct", "exceptions"],
        ascending=[False, False],
    ).reset_index(drop=True)