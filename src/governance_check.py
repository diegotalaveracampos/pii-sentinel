"""
governance_check.py
───────────────────────────────────────────────────────────────────────────────
Automated PII Audit & Compliance Validation Module
Bank Customer Churn — Data Governance & Risk Control Framework

Author  : Data Governance & Architecture Practice
Version : 1.0.0
Date    : April 2026

Regulatory Basis
────────────────
This module implements a preventive and detective control required under:
  - GDPR Article 5(1)(f): Personal data must be processed in a manner that
    ensures appropriate security, including protection against unauthorised
    or unlawful processing ("integrity and confidentiality" principle).
  - GDPR Article 32: Controllers must implement appropriate technical measures
    to ensure a level of security appropriate to the risk.
  - Enterprise Data Governance Policy (v3.1), Section 4.2: All data pipelines
    processing PII must include an automated compliance gate that detects
    unmasked personal data before downstream consumption.

Purpose
───────
This script simulates the compliance audit gate that a Tier-1 financial
institution would enforce at the point of data ingestion into an analytical
or machine learning pipeline. It performs the following checks:

  1. Detects whether PII-classified columns (as defined in the Data Dictionary)
     are present in the dataset in plain-text, unmasked form.
  2. Validates that critical PII fields (Surname, CustomerId) have been
     tokenised or masked prior to pipeline ingestion.
  3. Emits structured compliance alerts consumable by SIEM (Security
     Information and Event Management) systems and the Data Governance Office.

Control Classification : Detective + Preventive
Control ID             : CTL-001-C (ref. risk_remediation.md / RISK-001)
Risk Addressed         : PII Data Leakage via Plain-Text Exposure (RISK-001)
Escalation Trigger     : COMPLIANCE BREACH → DGO notification within 24h SLA
───────────────────────────────────────────────────────────────────────────────
"""

import re
import sys
import logging
import os

# ─── Third-party dependency ────────────────────────────────────────────────────
# pandas is the only external dependency. It is used strictly for data ingestion
# and column-level inspection. No data is written back or exported by this script.
try:
    import pandas as pd
except ImportError:
    # If pandas is not available, the script cannot proceed. This is an
    # infrastructure-level failure — raise a clear, actionable error.
    sys.exit(
        "[FATAL] pandas is not installed. Run: pip install pandas"
    )

# ─── Logging Configuration ─────────────────────────────────────────────────────
# Structured logging is used to produce audit-grade output.
# Log records are formatted to be parseable by SIEM systems (e.g., Splunk, ELK).
#
# Format: LEVEL | TIMESTAMP | MODULE | MESSAGE
# This format is intentionally terse and machine-readable to facilitate
# automated ingestion by monitoring pipelines.
logging.basicConfig(
    level=logging.DEBUG,
    format="%(levelname)-8s | %(asctime)s | %(module)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ─── PII Column Registry ────────────────────────────────────────────────────────
# This registry defines the columns classified as PII under the Enterprise Data
# Classification Policy and GDPR Art. 4(1).
#
# WHY THIS MATTERS:
#   - `Surname` is a DIRECT personal identifier. Its presence in plain text in
#     any analytical environment constitutes a GDPR Art. 32 breach.
#   - `CustomerId` is a UNIQUE identifier that, when cross-referenced with the
#     bank's Customer Information File (CIF), directly identifies a natural
#     person. It must be tokenised (replaced with a non-reversible surrogate)
#     before leaving the secure data zone.
#
# If additional columns are reclassified as PII by the Data Governance
# Committee, they must be added to this registry — not hardcoded inline.
PII_COLUMNS: list[str] = [
    "Surname",      # Direct personal identifier — GDPR Art. 4(1) — Category: PII
    "CustomerId",   # Unique linkage key to CIF — GDPR Art. 4(1) — Category: PII/Confidential
]

# ─── Approved Remediation Signatures ──────────────────────────────────────────
# The audit engine recognises two approved remediation formats produced by
# src/preprocess.py. Values matching these patterns are considered compliant;
# all other non-null values are treated as plain-text PII and flagged.
#
#   HMAC_SHA256_PATTERN — matches the 64-character lowercase hex digest produced
#     by CTL-001-A tokenisation (HMAC-SHA256). Any CustomerId value that does NOT
#     match this pattern is a plain-text identifier and constitutes a breach.
#
#   MASKED_SENTINEL — the literal string written by CTL-001-B masking. Any
#     Surname value that is not this exact sentinel is a plain-text surname.

_HMAC_SHA256_PATTERN: re.Pattern = re.compile(r'^[0-9a-f]{64}$')
_MASKED_SENTINEL: str = "MASKED"

# Field-level compliance validators.
# Keys must match entries in PII_COLUMNS.
# Each value is a callable(series) -> bool: True means the column is COMPLIANT.
_FIELD_VALIDATORS: dict = {
    "CustomerId": lambda s: s.dropna().astype(str).apply(
        lambda v: bool(_HMAC_SHA256_PATTERN.match(v))
    ).all(),
    "Surname": lambda s: (s.dropna().astype(str) == _MASKED_SENTINEL).all(),
}


def detect_pii_plain_text(df: pd.DataFrame) -> list[str]:
    """
    Inspect a DataFrame for the presence of PII columns in plain-text form.

    This function implements CTL-001-C as defined in the Risk Remediation Register
    (RISK-001). It checks whether columns classified as PII under the Enterprise
    Data Dictionary are present in the dataset without evidence of tokenisation
    or masking.

    WHY THIS CONTROL IS NECESSARY:
        In organisations with distributed analytical environments (notebooks,
        datalakes, ML platforms), PII frequently propagates beyond secure data
        zones because governance enforcement is applied inconsistently. This
        function acts as a programmatic checkpoint that enforces the governance
        policy defined in docs/data_dictionary.md at the point of pipeline entry.

        Without this control, a data scientist could inadvertently train a model
        on raw Surname or CustomerId values, persist them in experiment tracking
        logs (e.g., MLflow), or expose them in model artefacts — all of which
        constitute GDPR Art. 32 compliance failures.

    Parameters
    ----------
    df : pd.DataFrame
        The DataFrame loaded from the input CSV file. This object is inspected
        read-only; no modifications are made to it.

    Returns
    -------
    list[str]
        A list of column names that are detected as plain-text PII.
        An empty list indicates no PII violations were found.
    """
    violations: list[str] = []

    for col in PII_COLUMNS:
        # Check 1: Is the PII column present in the dataset at all?
        # Presence of the column name without masking/tokenisation applied
        # at source is itself a governance control failure.
        if col not in df.columns:
            logger.info(
                "Column '%s' not found in dataset. "
                "Verify data dictionary alignment — column may have been "
                "renamed or dropped upstream.",
                col,
            )
            continue

        # Check 2: Does the column contain any non-null values?
        # A column that is present but entirely null may indicate a masking
        # operation that nullified the field — this is a valid (if suboptimal)
        # anonymisation technique. Flag only if actual data is present.
        non_null_count = df[col].notna().sum()
        if non_null_count == 0:
            logger.info(
                "Column '%s' is present but entirely null. "
                "Verify whether null-fill was applied as a masking technique. "
                "Flagging as borderline — manual review recommended.",
                col,
            )
            # Even all-null PII columns are flagged for human review.
            # Null-fill is not an approved anonymisation method per policy.
            violations.append(col)
            continue

        # Check 3: Format validation against approved remediation signature.
        # A compliant column must contain ONLY values that match the approved
        # remediation format defined in _FIELD_VALIDATORS.
        #
        # - CustomerId: every value must be a 64-char HMAC-SHA256 hex token.
        # - Surname:    every value must be the literal sentinel "MASKED".
        #
        # IMPORTANT: Do NOT log raw field values. Log only structural metadata
        # (row count, dtype) to avoid writing PII into audit logs — which would
        # itself compound the compliance breach being detected.
        validator = _FIELD_VALIDATORS.get(col)
        if validator is not None and validator(df[col]):
            # All values match the approved remediation format — compliant.
            logger.info(
                "Column '%s': %d non-null value(s) present. "
                "Format validation PASSED — approved remediation signature detected. "
                "No plain-text PII exposure.",
                col,
                non_null_count,
            )
            continue

        # Values are present but do NOT match any approved remediation format.
        # This indicates the column contains plain-text PII.
        logger.debug(
            "Column '%s': %d non-null value(s) present. "
            "Format validation FAILED — plain-text PII pattern detected.",
            col,
            non_null_count,
        )
        violations.append(col)

    return violations


def run_governance_audit(filepath: str) -> int:
    """
    Execute the full governance audit pipeline for a given dataset file.

    This is the primary entrypoint for the compliance audit workflow. It:
      1. Validates the input file path (existence, extension).
      2. Ingests the CSV file using pandas.
      3. Invokes the PII detection engine.
      4. Emits structured compliance alerts or a PASSED status.
      5. Returns an exit code suitable for CI/CD pipeline integration.

    WHY A STRUCTURED EXIT CODE:
        In enterprise data pipelines (e.g., Apache Airflow, Azure Data Factory,
        AWS Glue), tasks are typically orchestrated and their success/failure
        determined by exit codes. Returning exit code 1 on a compliance breach
        allows this audit module to act as a hard pipeline gate — blocking
        downstream processing until PII violations are remediated.

    Parameters
    ----------
    filepath : str
        Absolute or relative path to the CSV dataset file to be audited.

    Returns
    -------
    int
        0  — Audit passed. No PII violations detected. Safe for downstream use.
        1  — Compliance breach detected. Pipeline must be halted.
        2  — Operational failure (file not found, invalid format, etc.)
    """
    logger.info("=" * 72)
    logger.info("GOVERNANCE AUDIT INITIATED")
    logger.info("Control Reference : CTL-001-C | Risk Reference: RISK-001")
    logger.info("Regulatory Basis  : GDPR Art. 5(1)(f), Art. 32")
    logger.info("Target File       : %s", os.path.basename(filepath))
    logger.info("=" * 72)

    # ── Step 1: File Validation ──────────────────────────────────────────────
    # Validate existence and format before attempting ingestion.
    # This prevents misleading error messages from pandas obscuring the root cause.
    if not os.path.exists(filepath):
        logger.error(
            "OPERATIONAL FAILURE: File not found at path: '%s'. "
            "Verify the file path and resubmit.",
            filepath,
        )
        return 2

    if not filepath.lower().endswith(".csv"):
        logger.warning(
            "WARNING: File extension is not '.csv'. "
            "This module is designed for CSV ingestion. "
            "Proceeding — but verify file format before relying on results.",
        )

    # ── Step 2: Data Ingestion ───────────────────────────────────────────────
    # Load the dataset into a DataFrame for inspection.
    # dtype=str ensures all columns are loaded as strings, preventing pandas
    # from silently converting CustomerId (integer) in a way that would bypass
    # our plain-text detection heuristic.
    try:
        df = pd.read_csv(filepath, dtype=str)
        logger.info(
            "Dataset loaded successfully. "
            "Dimensions: %d row(s) × %d column(s). "
            "Columns detected: %s",
            df.shape[0],
            df.shape[1],
            list(df.columns),
        )
    except Exception as exc:
        logger.error(
            "OPERATIONAL FAILURE: Unable to parse dataset. "
            "Error: %s. "
            "Verify file encoding (expected UTF-8) and delimiter (expected comma).",
            exc,
        )
        return 2

    # ── Step 3: PII Detection ────────────────────────────────────────────────
    # Invoke the PII plain-text detection engine.
    logger.info("Initiating PII plain-text detection scan...")
    violations = detect_pii_plain_text(df)

    # ── Step 4: Compliance Verdict ───────────────────────────────────────────
    if violations:
        # COMPLIANCE BREACH — PII detected in plain text.
        # This is a CRITICAL severity event. The following log entries are
        # designed to be ingested by a SIEM system and routed to the
        # Data Governance Office (DGO) alert queue.
        logger.critical("=" * 72)
        logger.critical("COMPLIANCE BREACH DETECTED")
        logger.critical("Severity  : CRITICAL")
        logger.critical("Action    : HALT PIPELINE — Do NOT proceed to downstream processing.")
        logger.critical("Escalation: Notify Data Governance Office within 24-hour SLA.")
        logger.critical("-" * 72)
        for col in violations:
            logger.critical(
                "COMPLIANCE BREACH: PII column '%s' detected in plain text. "
                "Tokenisation or masking must be applied before re-submission.",
                col,
            )
        logger.critical("-" * 72)
        logger.critical(
            "SUMMARY: %d compliance violation(s) identified across %d PII field(s).",
            len(violations),
            len(violations),
        )
        logger.critical(
            "REMEDIATION: Apply tokenisation (CustomerId) and masking (Surname) "
            "per CTL-001-A and CTL-001-B in docs/risk_remediation.md.",
        )
        logger.critical("=" * 72)
        return 1

    else:
        # AUDIT PASSED — No plain-text PII detected.
        # The dataset may proceed to downstream processing subject to
        # all other applicable governance controls (access control, encryption).
        logger.info("=" * 72)
        logger.info("AUDIT PASSED")
        logger.info(
            "No plain-text PII fields detected in the submitted dataset."
        )
        logger.info(
            "Dataset is compliant for downstream analytical processing "
            "subject to applicable RBAC and encryption controls."
        )
        logger.info(
            "Data Lineage: Register this dataset in the Enterprise Data "
            "Catalogue before initiating model development."
        )
        logger.info("=" * 72)
        return 0


# ─── CLI Entrypoint ─────────────────────────────────────────────────────────────
# This module is designed to be executed from the command line as a standalone
# audit gate, or invoked programmatically within a data pipeline orchestration
# framework (e.g., Airflow PythonOperator, Azure Function, AWS Lambda).
#
# Usage:
#   python src/governance_check.py path/to/dataset.csv
#
# Exit codes:
#   0 → AUDIT PASSED   — Safe for downstream processing
#   1 → BREACH DETECTED — Pipeline must be halted and DGO notified
#   2 → OPERATIONAL FAILURE — File or format error; check inputs
if __name__ == "__main__":
    if len(sys.argv) != 2:
        logger.error(
            "USAGE ERROR: Incorrect number of arguments. "
            "Expected: python governance_check.py <path_to_csv_file>. "
            "Example: python src/governance_check.py data/customers.csv"
        )
        sys.exit(2)

    input_filepath = sys.argv[1]
    exit_code = run_governance_audit(filepath=input_filepath)
    sys.exit(exit_code)
