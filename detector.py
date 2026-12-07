import pandas as pd


class Schema:
    def __init__(
        self,
        fields: dict[str, str],
        required: tuple[str, ...] = (),
        chronology: tuple[tuple[str, str], ...] = (),
    ) -> None:
        self.fields = fields
        self.required = required
        self.chronology = chronology


DEFAULT_SCHEMA = Schema(
    fields={
        "sexe du patient": "category",
        "date de naissance": "year",
        "date de diagnostic": "year",
        "stade du cancer": "category",
        "sous-type": "category",
        "date de traitement 1": "year",
    },
    chronology=(
        ("date de naissance", "date de diagnostic"),
        ("date de diagnostic", "date de traitement 1"),
    ),
)


def _text(values: pd.Series) -> pd.Series:
    return values.astype("string").str.strip().replace("", pd.NA)


def _parse_years(text: pd.Series) -> pd.Series:
    years = pd.to_numeric(text, errors="coerce")
    return years.where(years.isin(range(1, 10000)))


def find_anomalies(
    expert: pd.DataFrame, extracted: pd.DataFrame, schema: Schema = DEFAULT_SCHEMA
) -> pd.DataFrame:
    for table in (expert, extracted):
        if not table.columns.is_unique:
            raise ValueError("Column names must be unique")
        missing = schema.fields.keys() - table.columns
        if missing:
            raise ValueError(f"Missing columns: {missing}")

    table = extracted.reset_index(drop=True)
    findings = []

    def flag(mask: pd.Series, field: str, reason: str) -> None:
        flagged_rows = table.index[mask.fillna(False)]
        for i in flagged_rows:
            findings.append((i + 1, field, table.at[i, field], reason))

    years = {}
    for field, kind in schema.fields.items():
        reference = _text(expert[field]).dropna()
        if reference.empty:
            raise ValueError(f"Expert column {field!r} is empty")

        text = _text(table[field])

        # Missing required value
        if field in schema.required:
            flag(text.isna(), field, "Missing required value")

        # Unseen category
        if kind == "category":
            unseen = text.notna() & ~text.isin(reference)
            flag(unseen, field, "Category absent from expert data")
            continue

        if kind != "year":
            raise ValueError(f"Unknown field type: {kind}")
        reference_years = _parse_years(reference)
        if reference_years.isna().any():
            raise ValueError(f"Expert column {field!r} contains invalid years")

        # Invalid year
        values = _parse_years(text)
        years[field] = values
        flag(text.notna() & values.isna(), field, "Invalid year")

        # Year outside expert range
        low, high = reference_years.min(), reference_years.max()
        outside = (values < low) | (values > high)
        flag(outside, field, f"Outside expert range [{low}, {high}]")

    # Events out of order
    for earlier, later in schema.chronology:
        flag(years[later] < years[earlier], later, f"Inconsistent: before {earlier}")

    return pd.DataFrame(findings, columns=["row", "variable", "value", "reason"])


def read_table(path: str) -> pd.DataFrame:
    return pd.read_csv(path, dtype="string", keep_default_na=False, skip_blank_lines=False)
