"""
preprocess.py
───────────────────────────────────────────────────────────────────────────────
PII Tokenisation & Masking Pipeline
Bank Customer Churn — Data Governance & Risk Control Framework

Author  : Data Governance & Architecture Practice
Version : 1.0.0
Date    : April 2026

Regulatory Basis
────────────────
This script implements two mandatory preventive controls from the Risk
Remediation Register (docs/risk_remediation.md):

  CTL-001-A: Tokenisation of `CustomerId`
    Replace the raw customer identifier with a non-reversible cryptographic
    surrogate key using HMAC-SHA256. This eliminates the direct linkage to the
    bank's Customer Information File (CIF) while preserving referential integrity
    within the analytical dataset (the same CustomerId always produces the same
    token, enabling consistent joins without exposing PII).

    Regulatory basis: GDPR Art. 4(5) — pseudonymisation; Art. 5(1)(c) — data
    minimisation; Art. 32 — appropriate technical measures.

  CTL-001-B: Masking of `Surname`
    Replace the raw surname with a non-reversible masked value. Unlike
    tokenisation, masked surnames are not intended to preserve referential
    integrity — they are redacted for analytical environments where the surname
    field carries no analytical utility but poses maximum re-identification risk.

    Regulatory basis: GDPR Art. 4(1) — personal data; Art. 5(1)(c) — data
    minimisation; Art. 25 — data protection by design and by default.

Workflow
────────
  INPUT:  data/churn_raw.csv       (plain-text PII — NEVER commit to Git)
  OUTPUT: data/churn_masked.csv    (PII-remediated — safe for analytical use)

  Run governance_check.py on the output to verify compliance:
    python src/governance_check.py data/churn_masked.csv

Usage
─────
  python src/preprocess.py [input_csv] [output_csv]

  Default paths:
    input:  data/churn_raw.csv
    output: data/churn_masked.csv

Security Note on the Tokenisation Key
──────────────────────────────────────
  In production, the HMAC secret key MUST be retrieved from a secrets manager
  (e.g., AWS Secrets Manager, Azure Key Vault, HashiCorp Vault). It must NOT
  be hardcoded in source code or committed to version control.

  For this portfolio demonstration, the key is read from the environment
  variable GOVERNANCE_TOKEN_KEY. If the variable is not set, a fixed
  demonstration key is used WITH a clear warning. This behaviour is
  acceptable only in non-production environments.
───────────────────────────────────────────────────────────────────────────────
"""

import sys
import os
import hmac
import hashlib
import logging

try:
    import pandas as pd
except ImportError:
    sys.exit("[FATAL] pandas is not installed. Run: pip install pandas")

# ─── Logging Configuration ──────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)-8s | %(asctime)s | %(module)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ─── Default I/O Paths ──────────────────────────────────────────────────────────
DEFAULT_INPUT  = os.path.join("data", "churn_raw.csv")
DEFAULT_OUTPUT = os.path.join("data", "churn_masked.csv")

# ─── Tokenisation Key Resolution ────────────────────────────────────────────────
# SECURITY: Read the HMAC key from an environment variable.
# In production: provision via secrets manager and inject as env var.
# In development/demo: falls back to a non-secret placeholder with a warning.
_ENV_KEY = os.environ.get("GOVERNANCE_TOKEN_KEY", "")

if _ENV_KEY:
    HMAC_KEY: bytes = _ENV_KEY.encode("utf-8")
    logger.info("Tokenisation key loaded from environment variable GOVERNANCE_TOKEN_KEY.")
else:
    # Demo fallback — NOT for production use.
    HMAC_KEY = b"demo-governance-key-2026-not-for-production"
    logger.warning(
        "GOVERNANCE_TOKEN_KEY environment variable not set. "
        "Using demonstration key. "
        "This MUST be replaced with a secrets-manager-provisioned key in production."
    )


# ─── Core Transformation Functions ──────────────────────────────────────────────

def tokenise_value(raw_value: str) -> str:
    """
    Replace a plain-text PII value with a deterministic HMAC-SHA256 token.

    WHY HMAC-SHA256 AND NOT SHA256 ALONE:
        A plain SHA256 hash is vulnerable to rainbow table attacks — a
        pre-computed table of hash values for common inputs (e.g., common
        surnames). HMAC introduces a secret key into the hashing process,
        making the output computationally infeasible to reverse without the key.
        This satisfies GDPR Art. 4(5) pseudonymisation requirements.

    WHY DETERMINISTIC:
        CustomerId tokenisation must be deterministic (same input → same token)
        to preserve referential integrity across datasets. This allows joining
        the masked churn dataset with other masked datasets by token key,
        without ever reconstructing the raw PII value.

    Parameters
    ----------
    raw_value : str
        The plain-text PII value to tokenise (e.g., "15634319").

    Returns
    -------
    str
        A 64-character hexadecimal HMAC-SHA256 token (e.g., "3a9f2c1d...").
    """
    token = hmac.new(
        HMAC_KEY,
        msg=str(raw_value).encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()
    return token


def mask_surname(raw_value: str) -> str:
    """
    Replace a plain-text surname with a non-reversible masked representation.

    Unlike tokenisation, masking does not preserve referential integrity.
    The output is a fixed redaction indicator — the field is preserved in the
    schema to avoid breaking downstream pipelines, but the value carries no
    analytical content and cannot be used to re-identify the data subject.

    Masking format: "MASKED" — a fixed string that is clearly identifiable
    as redacted data in any downstream system, preventing accidental use.

    Parameters
    ----------
    raw_value : str
        The plain-text surname to mask (e.g., "Smith").

    Returns
    -------
    str
        The string "MASKED" — a non-reversible redaction indicator.
    """
    # Even if the raw_value is null/NaN, return "MASKED" to ensure
    # the field does not accidentally reveal null patterns that could
    # be used to infer data subject characteristics.
    return "MASKED"


def apply_pii_controls(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply all PII remediation controls to the input DataFrame.

    Implements CTL-001-A (tokenisation) and CTL-001-B (masking) as defined
    in the Risk Remediation Register.

    Parameters
    ----------
    df : pd.DataFrame
        Raw dataset containing plain-text PII fields.

    Returns
    -------
    pd.DataFrame
        A copy of the dataset with PII fields remediated. The original
        DataFrame is not modified (defensive copy).
    """
    # Work on a copy — never mutate the raw input in place.
    # This ensures the raw dataset remains unchanged in memory if the caller
    # retains a reference to it.
    masked_df = df.copy()

    # ── CTL-001-A: Tokenise CustomerId ───────────────────────────────────────
    if "CustomerId" in masked_df.columns:
        logger.info("Applying CTL-001-A: Tokenising 'CustomerId' column...")
        masked_df["CustomerId"] = masked_df["CustomerId"].apply(
            lambda x: tokenise_value(x) if pd.notna(x) else "TOKENISED_NULL"
        )
        logger.info("CTL-001-A applied. 'CustomerId' replaced with HMAC-SHA256 tokens.")
    else:
        logger.warning(
            "'CustomerId' column not found. "
            "CTL-001-A not applied. Verify data dictionary alignment."
        )

    # ── CTL-001-B: Mask Surname ──────────────────────────────────────────────
    if "Surname" in masked_df.columns:
        logger.info("Applying CTL-001-B: Masking 'Surname' column...")
        masked_df["Surname"] = masked_df["Surname"].apply(mask_surname)
        logger.info("CTL-001-B applied. 'Surname' replaced with 'MASKED' redaction indicator.")
    else:
        logger.warning(
            "'Surname' column not found. "
            "CTL-001-B not applied. Verify data dictionary alignment."
        )

    return masked_df


def run_preprocessing_pipeline(input_path: str, output_path: str) -> int:
    """
    Execute the full PII remediation pipeline.

    Loads the raw dataset, applies all PII controls, saves the remediated
    output, and returns an exit code for CI/CD pipeline integration.

    Parameters
    ----------
    input_path  : str — Path to the raw CSV file containing plain-text PII.
    output_path : str — Path to write the PII-remediated output CSV.

    Returns
    -------
    int
        0 — Pipeline completed successfully.
        1 — Input file not found or unreadable.
        2 — Output write failure.
    """
    logger.info("=" * 72)
    logger.info("PII REMEDIATION PIPELINE INITIATED")
    logger.info("Control References : CTL-001-A (Tokenisation), CTL-001-B (Masking)")
    logger.info("Input              : %s", input_path)
    logger.info("Output             : %s", output_path)
    logger.info("=" * 72)

    # ── Step 1: Load raw dataset ─────────────────────────────────────────────
    if not os.path.exists(input_path):
        logger.error("Input file not found: '%s'", input_path)
        return 1

    try:
        raw_df = pd.read_csv(input_path, dtype=str)
        logger.info(
            "Raw dataset loaded: %d row(s) × %d column(s).",
            raw_df.shape[0],
            raw_df.shape[1],
        )
    except Exception as exc:
        logger.error("Failed to load input file: %s", exc)
        return 1

    # ── Step 2: Apply PII controls ───────────────────────────────────────────
    masked_df = apply_pii_controls(raw_df)

    # ── Step 3: Write output ─────────────────────────────────────────────────
    # Ensure output directory exists.
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    try:
        masked_df.to_csv(output_path, index=False)
        logger.info(
            "Remediated dataset written to: '%s'. "
            "Dimensions: %d row(s) × %d column(s).",
            output_path,
            masked_df.shape[0],
            masked_df.shape[1],
        )
    except Exception as exc:
        logger.error("Failed to write output file: %s", exc)
        return 2

    logger.info("=" * 72)
    logger.info("REMEDIATION COMPLETE")
    logger.info(
        "Next step: Run compliance audit to verify output is PII-free:"
    )
    logger.info("  python src/governance_check.py %s", output_path)
    logger.info("=" * 72)
    return 0


# ─── CLI Entrypoint ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) == 1:
        in_path  = DEFAULT_INPUT
        out_path = DEFAULT_OUTPUT
    elif len(sys.argv) == 3:
        in_path  = sys.argv[1]
        out_path = sys.argv[2]
    else:
        logger.error(
            "USAGE: python src/preprocess.py [input_csv] [output_csv]\n"
            "  Default: python src/preprocess.py  "
            "(uses data/churn_raw.csv → data/churn_masked.csv)"
        )
        sys.exit(1)

    exit_code = run_preprocessing_pipeline(in_path, out_path)
    sys.exit(exit_code)
