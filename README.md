# pii-sentinel: Bank Customer Churn Governance Framework

![Status](https://img.shields.io/badge/Status-Active-brightgreen)
![Compliance](https://img.shields.io/badge/Compliance-GDPR%20%7C%20PII-blue)
![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Tests](https://img.shields.io/badge/Tests-27%20passed-brightgreen)
![CI](https://github.com/diegotalaveracampos/pii-sentinel/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## Quick Start — No Kaggle Account Required

A 10-row PII-remediated sample dataset is included in the repository. Clone and run the full pipeline immediately:

```bash
git clone https://github.com/diegotalaveracampos/pii-sentinel.git
cd pii-sentinel
pip install -r requirements.txt

# Run compliance audit on the included sample
python src/governance_check.py data/churn_sample_masked.csv

# Run full test suite
python -m pytest tests/ -v
```

> To run against the full 10,000-row dataset, download `churn_raw.csv` from [Kaggle](https://www.kaggle.com/datasets/shantanudhakadd/bank-customer-churn-prediction), place it in `data/`, then run `python src/preprocess.py`.

---

## Overview

This repository presents an enterprise-grade **Data Governance and Risk Control Framework** applied to a Bank Customer Churn dataset. The project simulates the governance controls that a Tier-1 financial institution would implement prior to onboarding customer data into an analytical pipeline or machine learning environment.

The framework addresses three critical governance pillars:

1. **Data Classification & Sensitivity Management** — Systematic categorisation of all data fields by sensitivity level (PII, Confidential, Internal, Public) in alignment with GDPR Article 4 definitions and enterprise data classification policies.
2. **Risk Identification & Remediation** — Identification of material data risks (PII exposure, demographic bias, financial data integrity) with corresponding compensatory controls consistent with ISO 27001 and BCBS 239 guidelines.
3. **Automated Compliance Auditing** — A Python-based governance audit module that performs real-time detection of unmasked Personally Identifiable Information (PII) in data pipelines, generating structured compliance breach alerts.

---

## Business Objective

Financial institutions operating under GDPR, CCPA, and internal data governance mandates must ensure that customer data is handled with the highest standards of confidentiality, integrity, and availability (CIA Triad). The mishandling of PII — such as customer surnames or unique identifiers — can result in:

- **Regulatory enforcement action** and material financial penalties (GDPR fines up to 4% of global annual turnover)
- **Reputational damage** affecting customer trust and institutional credibility
- **Model governance failures** where biased or unvalidated data degrades the reliability of credit risk or churn prediction models

This framework provides a blueprint for proactive risk remediation, replacing reactive incident response with systematic, auditable data governance controls.

---

## Dataset Schema

The dataset under governance scope contains the following fields representing anonymised bank customer records:

| Column | Description |
|---|---|
| `RowNumber` | Sequential record index |
| `CustomerId` | Unique customer identifier |
| `Surname` | Customer family name |
| `CreditScore` | Customer credit risk score |
| `Geography` | Customer country of residence |
| `Gender` | Customer gender |
| `Age` | Customer age in years |
| `Tenure` | Number of years as a bank customer |
| `Balance` | Current account balance |
| `NumOfProducts` | Number of bank products held |

> Full data classification, sensitivity levels, and governance policies are documented in [`docs/data_dictionary.md`](docs/data_dictionary.md).

---

## Dataset Source

The dataset used in this project is publicly available on Kaggle:

> **[Bank Customer Churn Prediction — Kaggle](https://www.kaggle.com/datasets/shantanudhakadd/bank-customer-churn-prediction)**

The raw file (`churn_raw.csv`) is **intentionally excluded from this repository** via `.gitignore`. Committing plain-text PII to version control constitutes a GDPR Art. 32 violation. To reproduce the full pipeline:

1. Download the dataset from Kaggle and save it as `data/churn_raw.csv`.
2. Run the remediation pipeline: `python src/preprocess.py`
3. Run the compliance audit: `python src/governance_check.py data/churn_masked.csv`

---

## Project Structure

```
pii-sentinel/
├── README.md                          # Project overview and usage instructions
├── requirements.txt                   # Python dependencies
├── .gitignore                         # Excludes raw PII data from version control
├── docs/
│   ├── data_dictionary.md             # Data classification and sensitivity catalogue
│   └── risk_remediation.md            # Risk register with compensatory controls
├── src/
│   ├── governance_check.py            # Automated PII audit and compliance validation module
│   └── preprocess.py                  # PII remediation pipeline (tokenisation + masking)
├── notebooks/
│   └── churn_eda.ipynb                # Governance-gated exploratory data analysis
├── tests/
│   └── test_governance.py             # Pytest suite — 27 tests covering all modules
└── presentation/
    └── executive_summary.md           # Executive-level governance framework summary
```

---

## Technology Stack

| Technology | Version | Purpose |
|---|---|---|
| Python | 3.9+ | Core scripting and automation |
| Pandas | 2.x | Data ingestion, profiling, and column-level inspection |
| pytest | 8.x | Automated test suite (27 tests) |
| Markdown | — | Structured documentation (data dictionary, risk register) |
| Git | 2.x+ | Version control and audit trail for governance artefacts |

---

## Usage Instructions

### Prerequisites

Ensure Python 3.9 or later is installed. Install all dependencies:

```bash
pip install -r requirements.txt
```

### Running the Governance Audit

The audit module accepts a CSV file path as a command-line argument and performs automated PII detection:

```bash
python src/governance_check.py path/to/your/dataset.csv
```

**Expected output — Compliance Breach detected:**

```
CRITICAL | COMPLIANCE BREACH: PII column 'Surname' detected in plain text. Immediate remediation required.
CRITICAL | COMPLIANCE BREACH: PII column 'CustomerId' detected in plain text. Immediate remediation required.
CRITICAL | 2 compliance violation(s) identified. Escalate to Data Governance Office immediately.
```

**Expected output — Audit passed:**

```
INFO | Governance audit initiated. Target file: dataset.csv
INFO | AUDIT PASSED: No plain-text PII fields detected. Dataset is compliant for downstream processing.
```

### Reviewing Governance Documentation

| Document | Location | Purpose |
|---|---|---|
| Data Dictionary | `docs/data_dictionary.md` | Field-level sensitivity classification |
| Risk Register | `docs/risk_remediation.md` | Risk catalogue with remediation controls |
| Executive Summary | `presentation/executive_summary.md` | Stakeholder-facing governance overview |

### Running the Tests

The test suite validates all governance controls end-to-end against the real dataset:

```bash
python -m pytest tests/ -v
```

**Expected output:**

```
collected 27 items

tests/test_governance.py::TestDetectPiiPlainText::test_plain_text_pii_triggers_violations PASSED
tests/test_governance.py::TestDetectPiiPlainText::test_masked_df_passes_clean PASSED
...
tests/test_governance.py::TestRunPreprocessingPipeline::test_pipeline_output_passes_audit PASSED
tests/test_governance.py::TestRunPreprocessingPipeline::test_pipeline_preserves_column_count PASSED

============================== 27 passed in 1.31s ==============================
```

Key test coverage:

| Module | Tests | Coverage |
|---|---|---|
| `governance_check.py` | 10 | PII detection, breach/pass/error exit codes, edge cases |
| `preprocess.py` | 17 | Tokenisation format, masking, immutability, end-to-end pipeline |

---

## Regulatory Alignment

This framework is designed with reference to the following regulatory and industry standards:

- **GDPR (EU) 2016/679** — Data protection and privacy requirements for EU residents
- **CCPA** — California Consumer Privacy Act (secondary reference)
- **BCBS 239** — Principles for effective risk data aggregation and risk reporting
- **ISO/IEC 27001** — Information security management system requirements
- **NIST Privacy Framework** — Voluntary guidance for managing privacy risks

---

## License

This project is licensed under the MIT License. It is intended for portfolio and educational purposes. No real customer data has been used or stored in this repository.

---

*Maintained by: pii-sentinel*
*Classification: Internal Use — Portfolio Artefact*
