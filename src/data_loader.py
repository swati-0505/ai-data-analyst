import io
import re
import warnings
import pandas as pd

MAX_MB = 50
class DataValidationError(ValueError):
    """Raised when a CSV file is invalid or cannot be loaded."""
    pass
def table_name(filename: str) -> str:
    """'Sales Data (1).csv' -> 'sales_data_1' (safe SQL identifier)."""
    stem = re.sub(r"\.[^.]*$", "", filename)
    name = re.sub(r"\W+", "_", stem).strip("_").lower() or "table"
    return f"t_{name}" if name[0].isdigit() else name

def _clean_columns(columns) -> list:
    cleaned = []
    for i, c in enumerate(columns):
        name = re.sub(r"\W+", "_", str(c).strip()).strip("_").lower() or f"col_{i}"
        cleaned.append(f"c_{name}" if name[0].isdigit() else name)
    return cleaned

def _parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    for c in df.columns:
        is_text = pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_string_dtype(df[c])
        if is_text and re.search(r"date|time|month|day", c):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(df[c], errors="coerce")
            if parsed.notna().mean() >= 0.8:  # only convert if it really is a date column
                df[c] = parsed
    return df
def load_csv(file, max_mb: int = MAX_MB) -> pd.DataFrame:
    """Read and validate a CSV (file-like object or bytes). Raises DataValidationError."""
    raw = file.read() if hasattr(file, "read") else file
    if not raw or not raw.strip():
        raise DataValidationError("file is empty")
    if len(raw) > max_mb * 1024 * 1024:
        raise DataValidationError(f"file is larger than {max_mb} MB")

    df = None
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            df = pd.read_csv(io.BytesIO(raw), encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
        except pd.errors.EmptyDataError:
            raise DataValidationError("file has no data")
        except pd.errors.ParserError as e:
            raise DataValidationError(f"could not parse CSV ({e})")
    if df is None:
        raise DataValidationError("could not decode file")
    if df.empty:
        raise DataValidationError("file has a header but no rows")

    df.columns = _clean_columns(df.columns)
    if df.columns.duplicated().any():
        dups = sorted(set(df.columns[df.columns.duplicated()]))
        raise DataValidationError(f"duplicate column names: {dups}")
    return _parse_dates(df)
def schema_summary(tables: dict) -> str:
    """Compact description of all tables for the LLM (schema + 3 sample rows only)."""
    parts = []
    for name, df in tables.items():
        cols = ", ".join(f"{c} ({t})" for c, t in df.dtypes.astype(str).items())
        parts.append(f"Table `{name}` - {len(df)} rows\nColumns: {cols}\n"
                     f"Sample rows:\n{df.head(3).to_string(index=False)}")
    return "\n\n".join(parts) if parts else "No tables uploaded."