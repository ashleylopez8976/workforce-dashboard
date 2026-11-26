import math

import pandas as pd


REQUIRED_COLUMNS = [
    "date",
    "agent_id",
    "department",
    "status",
    "hours",
]


def read_staffing_csv(source):
    try:
        data = pd.read_csv(
            source,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig",
        )
    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError,
    ) as error:
        raise ValueError(
            "The file could not be read. Please upload a valid UTF-8 CSV."
        ) from error

    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {', '.join(missing)}."
        )

    if data.empty:
        raise ValueError("The CSV must contain at least one activity record.")

    if len(data) > 10000:
        raise ValueError("Please upload a CSV with 10,000 records or fewer.")

    # Keep only the columns used by the dashboard.
    data = data[REQUIRED_COLUMNS].copy()

    for column in REQUIRED_COLUMNS:
        data[column] = data[column].str.strip()

        if data[column].eq("").any():
            raise ValueError(
                f"The '{column}' column contains an empty value."
            )

    dates = pd.to_datetime(
        data["date"],
        format="%Y-%m-%d",
        errors="coerce",
    )

    if dates.isna().any():
        raise ValueError("Dates must be valid and use YYYY-MM-DD format.")

    data["date"] = dates.dt.strftime("%Y-%m-%d")

    hours = pd.to_numeric(data["hours"], errors="coerce")

    if not hours.map(math.isfinite).all():
        raise ValueError("Hours must contain valid, finite numbers.")

    if ((hours < 0) | (hours > 24)).any():
        raise ValueError("Hours for each record must be between 0 and 24.")

    data["hours"] = hours

    daily_hours = data.groupby(["date", "agent_id"])["hours"].sum()

    if (daily_hours > 24).any():
        raise ValueError(
            "An agent's combined hours cannot exceed 24 on one date."
        )

    return data