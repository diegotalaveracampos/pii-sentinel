# Risk Remediation Register — Bank Customer Churn Dataset

**Document Classification:** Internal — Data Governance Artefact
**Framework Reference:** ISO/IEC 27001 | GDPR Art. 32 | BCBS 239 | Enterprise Risk Management Policy v2.4
**Last Reviewed:** April 2026
**Risk Owner:** Chief Risk Officer (CRO) Office
**Data Governance Contact:** Enterprise Data Governance Team

---

## Purpose

This Risk Remediation Register identifies, assesses, and documents the compensatory controls applicable to the material data risks associated with the Bank Customer Churn dataset. Each risk entry follows the enterprise risk management taxonomy: **Risk Identification → Impact Assessment → Likelihood → Compensatory Controls → Residual Risk Status**.

This register is a mandatory governance artefact. All project teams consuming this dataset must acknowledge the risks herein and confirm that compensatory controls have been implemented prior to initiating any analytical workflow, model development activity, or data export.

---

## Risk Severity Matrix

| Likelihood \ Impact | Low | Medium | High | Critical |
|---|---|---|---|---|
| **High** | Medium | High | Critical | Critical |
| **Medium** | Low | Medium | High | Critical |
| **Low** | Low | Low | Medium | High |

---

## Risk Register

---

### RISK-001 — PII Data Leakage via Plain-Text Exposure

**Risk Category:** Data Privacy & Regulatory Compliance
**Regulatory Reference:** GDPR Art. 5(1)(f), Art. 32, Art. 83 | CCPA § 1798.81.5

| Attribute | Detail |
|---|---|
| **Risk Statement** | Fields `Surname` and `CustomerId`, classified as PII under GDPR Art. 4(1), may be ingested, processed, or stored in plain text within development environments, analytical notebooks, logs, or data exports — creating a material risk of unauthorised disclosure or data subject re-identification. |
| **Affected Fields** | `Surname` (PII), `CustomerId` (PII / Confidential) |
| **Likelihood** | High — PII is commonly mishandled in analytical and model development workflows where governance controls are not enforced at pipeline ingestion. |
| **Impact** | Critical — GDPR Art. 83(4) penalties of up to €10M or 2% of global annual turnover for Art. 32 violations; up to €20M or 4% for Art. 83(5) violations. Reputational damage and mandatory breach notification obligations under Art. 33. |
| **Inherent Risk Rating** | **Critical** |

**Compensatory Controls:**

| Control ID | Control Type | Control Description | Implementation Owner |
|---|---|---|---|
| CTL-001-A | **Preventive** | **Tokenisation** — Replace `CustomerId` values with non-reversible cryptographic surrogate tokens (e.g., HMAC-SHA256 or format-preserving encryption) prior to dataset ingestion in any non-production environment. Tokenisation must be performed at source system extraction, not at the point of consumption. | Data Engineering / Platform Team |
| CTL-001-B | **Preventive** | **Data Masking** — Apply deterministic masking to `Surname` field in all non-production environments (Development, Test, UAT). Masked values must not be reversible without access to the masking key, which is held exclusively by the Data Security team. | Data Engineering / Security Team |
| CTL-001-C | **Detective** | **Automated PII Scanning** — Deploy the `governance_check.py` audit module at pipeline ingestion checkpoints to detect plain-text PII fields. Any `COMPLIANCE BREACH` alert must trigger an automated escalation to the Data Governance Office (DGO) and be resolved within 24 hours per the Incident Response SLA. | Data Governance Team / DevOps |
| CTL-001-D | **Preventive** | **Role-Based Access Control (RBAC)** — Access to datasets containing unmasked PII must be restricted to authorised personnel via RBAC policies enforced at the data platform layer (e.g., column-level security in Databricks Unity Catalog or AWS Lake Formation). Access requests require approval from the Data Owner and a documented business justification. | IT Security / IAM Team |
| CTL-001-E | **Detective** | **Audit Logging** — All read and write operations on PII fields must generate immutable, tamper-evident audit logs retained for a minimum of 7 years in compliance with financial records retention requirements. Logs must capture: user identity, timestamp, operation type, and field accessed. | Platform Engineering / Compliance |

**Residual Risk Rating (Post-Controls):** **Medium** — Residual risk remains due to the inherent complexity of enforcing tokenisation consistently across distributed analytical environments. Quarterly access reviews and automated scanning reduce but do not eliminate residual exposure.

---

### RISK-002 — Demographic Bias in Machine Learning Models

**Risk Category:** Model Governance & Algorithmic Fairness
**Regulatory Reference:** GDPR Art. 22 | EU AI Act (High-Risk AI Systems) | EU Directive 2000/43/EC | EBA Guidelines on Internal Governance

| Attribute | Detail |
|---|---|
| **Risk Statement** | Fields `Gender`, `Geography`, and `Age` contain demographic attributes that may function as proxies for protected characteristics (ethnicity, nationality, age group) in machine learning models. Without systematic fairness controls, churn prediction models trained on this dataset may produce discriminatory outcomes, exposing the institution to regulatory enforcement, legal liability, and reputational harm. |
| **Affected Fields** | `Gender` (Internal), `Geography` (Internal), `Age` (Internal) |
| **Likelihood** | Medium — Demographic proxy effects in credit and customer behaviour models are well-documented in academic and regulatory literature (cf. EBA Discussion Paper on Machine Learning, 2021). The risk is elevated when model development lacks structured fairness review gates. |
| **Impact** | High — Discriminatory model outputs may violate GDPR Art. 22 (automated decision-making), trigger EBA supervisory scrutiny, and result in class action litigation. Reputational impact from adverse press coverage is significant. |
| **Inherent Risk Rating** | **High** |

**Compensatory Controls:**

| Control ID | Control Type | Control Description | Implementation Owner |
|---|---|---|---|
| CTL-002-A | **Preventive** | **Pre-Training Bias Audit** — Before any model is trained using demographic fields, a Fairness Impact Assessment (FIA) must be conducted by the Model Risk Management (MRM) team. The FIA must quantify potential disparate impact using fairness metrics including: Demographic Parity Difference, Equalised Odds, and Disparate Impact Ratio. Results must be documented in the model card and reviewed by the Data Governance Committee (DGC). | Model Risk Management Team |
| CTL-002-B | **Preventive** | **Feature Exclusion Protocol** — `Gender` must not be used as a direct input feature in any credit risk, churn prediction, or pricing model without explicit written approval from the MRM team and Legal & Compliance. Where approved, the decision rationale and fairness mitigation methodology must be documented in the Model Governance Register. | Data Science / MRM Team |
| CTL-002-C | **Detective** | **Post-Deployment Fairness Monitoring** — Models deployed to production must be subject to ongoing fairness monitoring via automated bias detection pipelines (e.g., Evidently AI, IBM AI Fairness 360). Monitoring reports must be reviewed quarterly. Any fairness metric breach (e.g., Demographic Parity Difference > 0.1) must trigger a model review and potential suspension. | MLOps / Model Risk Management |
| CTL-002-D | **Preventive** | **Model Governance Review Board** — All models consuming this dataset must pass through the institutional Model Governance Review Board prior to production deployment. The board includes representation from: Data Science, Risk Management, Legal & Compliance, and the Data Governance Office. | Chief Risk Officer Office |

**Residual Risk Rating (Post-Controls):** **Medium** — Pre-training FIA and post-deployment monitoring significantly reduce discriminatory outcome risk; however, emergent proxy effects in complex models (e.g., gradient boosting) may not be fully captured by current fairness metrics. Ongoing research and tooling maturation are required.

---

### RISK-003 — Unvalidated Financial Data Affecting Model Integrity

**Risk Category:** Data Quality & Model Reliability
**Regulatory Reference:** BCBS 239 — Principles 2 (Data Accuracy), 3 (Completeness), 6 (Adaptability) | SR 11-7 (Model Risk Management) | GDPR Art. 5(1)(d) — Accuracy Principle

| Attribute | Detail |
|---|---|
| **Risk Statement** | Fields `Balance` and `CreditScore` are financial indicators that may contain missing values, outliers, data entry errors, or stale data that were not detected or remediated prior to dataset creation. If consumed without validation, these fields will introduce corrupted signal into predictive models, degrading model performance, reliability, and regulatory defensibility. Under BCBS 239 and SR 11-7, institutions are required to ensure the accuracy and completeness of data used in risk models. |
| **Affected Fields** | `Balance` (Confidential), `CreditScore` (Confidential) |
| **Likelihood** | Medium — Data quality deficiencies in source banking systems are common, particularly for balance data that may reflect end-of-period snapshots rather than current balances, and for credit scores sourced from third-party bureau data with varying refresh cycles. |
| **Impact** | High — Model outputs based on corrupted financial data may misclassify customer risk profiles, leading to: erroneous retention or acquisition decisions, regulatory model validation failure (SR 11-7), and potential customer harm if churn predictions influence pricing or product offers. |
| **Inherent Risk Rating** | **High** |

**Compensatory Controls:**

| Control ID | Control Type | Control Description | Implementation Owner |
|---|---|---|---|
| CTL-003-A | **Preventive** | **Data Quality Rule Engine** — Implement a structured Data Quality (DQ) validation framework with the following minimum rules for financial fields: (1) `CreditScore` must fall within the range [300, 850]; values outside this range are flagged as INVALID. (2) `Balance` must be ≥ 0; negative balances require business justification. (3) Null or missing values in either field must not exceed a 2% threshold per data load; breaches trigger a pipeline hold and DGO notification. | Data Engineering / Data Quality Team |
| CTL-003-B | **Preventive** | **Data Lineage Tracking** — Full end-to-end data lineage must be documented for `Balance` and `CreditScore` from source system (core banking / credit bureau) through all transformation layers to the analytical consumption layer. Lineage metadata must be registered in the Enterprise Data Catalogue and updated with each pipeline execution. This enables root-cause analysis for quality failures and supports regulatory audit trails. | Data Engineering / Data Governance Team |
| CTL-003-C | **Detective** | **Statistical Profiling & Outlier Detection** — Prior to model training, automated statistical profiling must be executed on `Balance` and `CreditScore` using distribution analysis (mean, standard deviation, IQR, skewness). Outliers identified via the IQR method (values beyond Q1 – 1.5×IQR or Q3 + 1.5×IQR) must be reviewed by the data steward before inclusion. | Data Science / Data Engineering |
| CTL-003-D | **Detective** | **SLA-Based Data Freshness Monitoring** — Data currency SLAs must be defined for each source field: `CreditScore` must not be older than 90 days from the credit bureau refresh date; `Balance` must reflect the most recent end-of-day position. Automated monitoring alerts must notify the data steward if data freshness SLAs are breached prior to pipeline execution. | Data Engineering / Platform Operations |
| CTL-003-E | **Corrective** | **Remediation Workflow** — Data quality failures must be routed to a structured remediation workflow managed by the Data Steward. Remediation options include: (a) source system correction, (b) imputation using documented business rules (e.g., median imputation for `CreditScore` where business-justified), or (c) record exclusion with documented rationale. All remediation decisions must be logged for audit purposes. | Data Steward / Data Quality Team |

**Residual Risk Rating (Post-Controls):** **Low-Medium** — Automated DQ rules and lineage tracking substantially reduce the risk of corrupted financial data reaching model training pipelines. Residual risk exists where source system data quality cannot be controlled by the analytics team (e.g., third-party credit bureau refresh cycles).

---

## Risk Summary Dashboard

| Risk ID | Risk Title | Inherent Rating | Residual Rating | Primary Control |
|---|---|---|---|---|
| RISK-001 | PII Data Leakage via Plain-Text Exposure | Critical | Medium | Tokenisation + RBAC + Automated PII Scanning |
| RISK-002 | Demographic Bias in Machine Learning Models | High | Medium | Pre-Training Fairness Impact Assessment + MRM Review Board |
| RISK-003 | Unvalidated Financial Data Affecting Model Integrity | High | Low-Medium | DQ Rule Engine + Data Lineage Tracking + SLA Monitoring |

---

## Escalation & Review Protocol

- **Critical risks** must be escalated to the Chief Data Officer (CDO) and Chief Risk Officer (CRO) within 24 hours of identification.
- **High risks** must be reviewed by the Data Governance Committee (DGC) at the next scheduled meeting (monthly cadence).
- This register must be reviewed in full on a **quarterly basis** or following any material change to the dataset schema, processing pipeline, or regulatory landscape.
- All control failures must be logged in the enterprise **Audit Management System (AMS)** and tracked to resolution.

---

*Document Owner: Enterprise Data Governance Team*
*Review Cycle: Quarterly*
*Classification: Internal*
