"""
test_governance.py
───────────────────────────────────────────────────────────────────────────────
Automated Test Suite — pii-sentinel
Bank Customer Churn Governance Framework

Tests cover:
  - governance_check.py   : PII detection, audit pass/fail, edge cases
  - preprocess.py         : Tokenisation, masking, pipeline output
  - End-to-end pipeline   : raw → preprocess → audit → PASSED
"""

import sys
import os
import re
import pytest
import pandas as pd

# ── Ensure src/ is importable ────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import governance_check as gc
import preprocess as pp


# ═══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture
def raw_df():
    """Minimal DataFrame simulating plain-text PII — should trigger breach."""
    return pd.DataFrame({
        "RowNumber":     [1, 2],
        "CustomerId":    ["15634319", "15647311"],
        "Surname":       ["Smith", "Jones"],
        "CreditScore":   [619, 700],
        "Geography":     ["France", "Spain"],
        "Gender":        ["Female", "Male"],
        "Age":           [42, 35],
        "Tenure":        [2, 8],
        "Balance":       [0.0, 121090.0],
        "NumOfProducts": [1, 2],
    })


@pytest.fixture
def masked_df():
    """Minimal DataFrame with PII controls applied — should pass audit."""
    token = pp.tokenise_value("15634319")
    return pd.DataFrame({
        "RowNumber":     [1, 2],
        "CustomerId":    [pp.tokenise_value("15634319"), pp.tokenise_value("15647311")],
        "Surname":       ["MASKED", "MASKED"],
        "CreditScore":   [619, 700],
        "Geography":     ["France", "Spain"],
        "Gender":        ["Female", "Male"],
        "Age":           [42, 35],
        "Tenure":        [2, 8],
        "Balance":       [0.0, 121090.0],
        "NumOfProducts": [1, 2],
    })


@pytest.fixture
def real_raw_csv():
    """Path to the real raw dataset (skipped if not present)."""
    path = os.path.join(ROOT, "data", "churn_raw.csv")
    if not os.path.exists(path):
        pytest.skip("data/churn_raw.csv not found — skipping real-data tests.")
    return path


@pytest.fixture
def real_masked_csv():
    """Path to the real masked dataset (skipped if not present)."""
    path = os.path.join(ROOT, "data", "churn_masked.csv")
    if not os.path.exists(path):
        pytest.skip("data/churn_masked.csv not found — skipping real-data tests.")
    return path


# ═══════════════════════════════════════════════════════════════════════════════
# governance_check.py — Unit Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestDetectPiiPlainText:

    def test_plain_text_pii_triggers_violations(self, raw_df):
        """Raw Surname + CustomerId must both be flagged."""
        violations = gc.detect_pii_plain_text(raw_df)
        assert "Surname" in violations
        assert "CustomerId" in violations

    def test_masked_df_passes_clean(self, masked_df):
        """Properly masked/tokenised DF must return zero violations."""
        violations = gc.detect_pii_plain_text(masked_df)
        assert violations == [], f"Unexpected violations: {violations}"

    def test_missing_pii_columns_not_flagged(self):
        """DataFrame without PII columns should return no violations."""
        df = pd.DataFrame({
            "CreditScore": [619],
            "Balance": [0.0],
        })
        violations = gc.detect_pii_plain_text(df)
        assert violations == []

    def test_null_surname_still_flagged(self):
        """All-null Surname should still be flagged (null-fill is not approved masking)."""
        df = pd.DataFrame({
            "Surname":    [None, None],
            "CustomerId": [pp.tokenise_value("123"), pp.tokenise_value("456")],
        })
        violations = gc.detect_pii_plain_text(df)
        assert "Surname" in violations

    def test_partial_plain_text_flagged(self, masked_df):
        """If even one CustomerId is not a valid token, the column must be flagged."""
        masked_df = masked_df.copy()
        masked_df.loc[0, "CustomerId"] = "15634319"  # inject plain-text value
        violations = gc.detect_pii_plain_text(masked_df)
        assert "CustomerId" in violations

    def test_partial_unmasked_surname_flagged(self, masked_df):
        """If even one Surname is not 'MASKED', the column must be flagged."""
        masked_df = masked_df.copy()
        masked_df.loc[1, "Surname"] = "Smith"  # inject plain-text value
        violations = gc.detect_pii_plain_text(masked_df)
        assert "Surname" in violations


class TestRunGovernanceAudit:

    def test_nonexistent_file_returns_exit_2(self, tmp_path):
        code = gc.run_governance_audit(str(tmp_path / "ghost.csv"))
        assert code == 2

    def test_raw_csv_returns_exit_1(self, real_raw_csv):
        code = gc.run_governance_audit(real_raw_csv)
        assert code == 1, "Raw file must produce COMPLIANCE BREACH (exit 1)"

    def test_masked_csv_returns_exit_0(self, real_masked_csv):
        code = gc.run_governance_audit(real_masked_csv)
        assert code == 0, "Masked file must produce AUDIT PASSED (exit 0)"

    def test_csv_with_only_safe_columns_returns_exit_0(self, tmp_path):
        """File with no PII columns at all should pass."""
        safe_csv = tmp_path / "safe.csv"
        pd.DataFrame({"CreditScore": [700], "Balance": [500.0]}).to_csv(safe_csv, index=False)
        code = gc.run_governance_audit(str(safe_csv))
        assert code == 0


# ═══════════════════════════════════════════════════════════════════════════════
# preprocess.py — Unit Tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestTokeniseValue:

    _HMAC_SHA256_PATTERN = re.compile(r'^[0-9a-f]{64}$')

    def test_output_is_64_char_hex(self):
        token = pp.tokenise_value("15634319")
        assert self._HMAC_SHA256_PATTERN.match(token), f"Token format invalid: {token}"

    def test_same_input_same_token(self):
        """Tokenisation must be deterministic for referential integrity."""
        assert pp.tokenise_value("15634319") == pp.tokenise_value("15634319")

    def test_different_inputs_different_tokens(self):
        """Different customer IDs must produce distinct tokens."""
        assert pp.tokenise_value("15634319") != pp.tokenise_value("15647311")

    def test_integer_input_handled(self):
        """tokenise_value must handle non-string input gracefully."""
        token = pp.tokenise_value(15634319)
        assert self._HMAC_SHA256_PATTERN.match(token)


class TestMaskSurname:

    def test_returns_masked_sentinel(self):
        assert pp.mask_surname("Smith") == "MASKED"

    def test_null_input_returns_masked(self):
        assert pp.mask_surname(None) == "MASKED"

    def test_any_string_returns_masked(self):
        for name in ["Jones", "O'Brien", "García", "王"]:
            assert pp.mask_surname(name) == "MASKED"


class TestApplyPiiControls:

    def test_customerid_tokenised_in_output(self, raw_df):
        result = pp.apply_pii_controls(raw_df)
        pattern = re.compile(r'^[0-9a-f]{64}$')
        for val in result["CustomerId"]:
            assert pattern.match(str(val)), f"Non-tokenised value found: {val}"

    def test_surname_masked_in_output(self, raw_df):
        result = pp.apply_pii_controls(raw_df)
        assert (result["Surname"] == "MASKED").all()

    def test_raw_df_not_mutated(self, raw_df):
        """apply_pii_controls must not modify the original DataFrame."""
        original_customers = raw_df["CustomerId"].tolist()
        pp.apply_pii_controls(raw_df)
        assert raw_df["CustomerId"].tolist() == original_customers

    def test_non_pii_columns_unchanged(self, raw_df):
        result = pp.apply_pii_controls(raw_df)
        pd.testing.assert_series_equal(result["CreditScore"], raw_df["CreditScore"])
        pd.testing.assert_series_equal(result["Balance"], raw_df["Balance"])
        pd.testing.assert_series_equal(result["Geography"], raw_df["Geography"])

    def test_output_passes_governance_audit(self, raw_df):
        """Masking output of preprocess must yield zero PII violations."""
        result = pp.apply_pii_controls(raw_df)
        violations = gc.detect_pii_plain_text(result)
        assert violations == [], f"Remediated DF still has violations: {violations}"


class TestRunPreprocessingPipeline:

    def test_missing_input_returns_exit_1(self, tmp_path):
        code = pp.run_preprocessing_pipeline(
            str(tmp_path / "ghost.csv"),
            str(tmp_path / "out.csv"),
        )
        assert code == 1

    def test_pipeline_creates_output_file(self, real_raw_csv, tmp_path):
        out = str(tmp_path / "out.csv")
        code = pp.run_preprocessing_pipeline(real_raw_csv, out)
        assert code == 0
        assert os.path.exists(out)

    def test_pipeline_output_passes_audit(self, real_raw_csv, tmp_path):
        """Full pipeline: raw → preprocess → audit must exit 0."""
        out = str(tmp_path / "out.csv")
        pp.run_preprocessing_pipeline(real_raw_csv, out)
        code = gc.run_governance_audit(out)
        assert code == 0, "Pipeline output failed governance audit"

    def test_pipeline_preserves_row_count(self, real_raw_csv, tmp_path):
        """Masking must not drop or duplicate any records."""
        out = str(tmp_path / "out.csv")
        pp.run_preprocessing_pipeline(real_raw_csv, out)
        raw    = pd.read_csv(real_raw_csv)
        masked = pd.read_csv(out)
        assert len(masked) == len(raw)

    def test_pipeline_preserves_column_count(self, real_raw_csv, tmp_path):
        out = str(tmp_path / "out.csv")
        pp.run_preprocessing_pipeline(real_raw_csv, out)
        raw    = pd.read_csv(real_raw_csv)
        masked = pd.read_csv(out)
        assert masked.columns.tolist() == raw.columns.tolist()
