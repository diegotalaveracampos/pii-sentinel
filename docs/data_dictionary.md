# Data Dictionary — Bank Customer Churn Dataset

**Document Classification:** Internal — Data Governance Artefact
**Framework Reference:** GDPR Article 4 | Enterprise Data Classification Policy v3.1
**Last Reviewed:** April 2026
**Data Owner:** Chief Data Officer (CDO) Office
**Data Steward:** Enterprise Data Governance Team

---

## Purpose

This Data Dictionary serves as the authoritative catalogue for all fields contained within the Bank Customer Churn dataset. Each field is classified by sensitivity level, assigned an applicable governance policy, and — where required by regulatory or risk considerations — provided with a formal justification for its classification.

This document is a mandatory input to any data pipeline, model development initiative, or analytical project that consumes this dataset. Downstream consumers must adhere to the governance policies defined herein prior to processing.

---

## Classification Framework

Sensitivity levels are defined in accordance with the Enterprise Data Classification Standard, aligned with GDPR Article 4 and ISO/IEC 27001 Annex A.8:

| Level | Definition |
|---|---|
| **Public** | Data freely available or posing negligible risk if disclosed. No access restrictions required. |
| **Internal** | Data intended for internal use only. Disclosure to external parties requires authorisation. Indirect re-identification risk may exist. |
| **Confidential** | Sensitive business data. Access restricted to authorised personnel on a need-to-know basis. Encryption at rest and in transit required. |
| **PII** | Personally Identifiable Information as defined under GDPR Art. 4(1). Directly or indirectly identifies a natural person. Strictest controls apply: masking, tokenisation, and data minimisation are mandatory. |

---

## Data Dictionary Table

| # | Field Name | Data Type | Description | Sensitivity Level | Governance Policy | Justification / Notes |
|---|---|---|---|---|---|---|
| 1 | `RowNumber` | Integer | Sequential row index assigned during dataset construction. Does not carry semantic meaning beyond record ordering. | **Public** | No restrictions. May be retained in all environments including development and production. | Non-informative identifier. Not linkable to any natural person. Poses zero re-identification risk in isolation or in combination with other fields. |
| 2 | `CustomerId` | Integer | Unique numeric identifier assigned to each bank customer. Maps directly to customer master records in core banking systems. | **PII / Confidential** | **Tokenisation required** prior to use in any non-production environment. Access restricted via Role-Based Access Control (RBAC). Audit logging mandatory on all read/write operations. Must not be persisted in application logs or error messages. | Under GDPR Art. 4(1), `CustomerId` constitutes personal data as it uniquely identifies a natural person when cross-referenced with the bank's Customer Information File (CIF). Exposure of this field in plain text in analytical, development, or test environments violates the principle of data minimisation (GDPR Art. 5(1)(c)) and creates a high-probability linkage attack vector. Tokenisation replaces the raw value with a non-reversible surrogate key, preserving analytical utility while eliminating re-identification risk. |
| 3 | `Surname` | String | Customer family name as registered in the bank's KYC (Know Your Customer) records. | **PII** | **Masking / Anonymisation mandatory** in all non-production environments. Pseudonymisation required if retained for model training. Must not appear in plain text in data exports, dashboards, logs, or analytical outputs. Subject to right-to-erasure requests under GDPR Art. 17. | `Surname` is a direct personal identifier under GDPR Art. 4(1) and constitutes a Category 1 PII field. In combination with `Geography`, `Age`, or `Gender`, it creates a compounded re-identification risk even in aggregated datasets (cf. Narayanan & Shmatikoff re-identification research). Any processing of this field requires a documented legal basis under GDPR Art. 6. Masking in development environments is non-negotiable; pseudonymisation must be irreversible for analytical use cases. |
| 4 | `CreditScore` | Integer | Numerical score representing the customer's creditworthiness, typically ranging from 300 to 850. Derived from financial behaviour and payment history. | **Confidential** | **Encryption at rest** required. Access restricted to credit risk, data science, and compliance personnel. Must not be exposed in front-end applications or shared with third parties without a Data Sharing Agreement (DSA). Statistical outputs (e.g., model feature importance) must be reviewed before publication. | Credit score is a financial risk indicator with direct implications for lending decisions. Exposure could enable discriminatory practices or constitute a breach of financial confidentiality obligations. Regulated under FCRA (US) and financial data protection provisions within GDPR. |
| 5 | `Geography` | String (Categorical) | Customer country of residence at the time of record creation. Categorical values (e.g., France, Germany, Spain). | **Internal** | **Aggregation recommended** for external reporting. Treat as an indirect identifier in combination with other demographic fields. Do not use as a sole criterion for model decisions (potential proxy for protected characteristics under EU AI Act). | Geography alone is not PII; however, in combination with `Age`, `Gender`, and `Surname`, it significantly increases re-identification probability. Additionally, geographic segmentation in ML models may inadvertently introduce nationality or ethnicity as a proxy variable, raising fairness and discrimination concerns under GDPR Art. 22 and the EU AI Act. |
| 6 | `Gender` | String (Categorical) | Customer self-declared gender. Binary categorical values (e.g., Male, Female). | **Internal** | **Bias risk flag applied.** Must be included in pre-training fairness audits. Not to be used as a direct input feature in credit or churn models without documented bias assessment and model governance approval. Retain only where strictly necessary per GDPR data minimisation principle. | Gender is a protected characteristic under EU anti-discrimination law (Directive 2000/43/EC) and GDPR Art. 9 (in contexts where it intersects with sensitive data). Its use in predictive models without fairness controls creates legal and reputational exposure. A Fairness Impact Assessment (FIA) must be conducted before any model using this field is deployed. |
| 7 | `Age` | Integer | Customer age in years at time of record snapshot. | **Internal** | **Indirect identifier — aggregation preferred** in external outputs. Flag for age discrimination risk in model governance review. Do not bin or transform without documenting the rationale in model cards. | Age is an indirect identifier and, in combination with `Surname` and `Geography`, increases re-identification risk substantially. Furthermore, age-based segmentation in ML models may constitute age discrimination, which is prohibited under EU Directive 2000/78/EC. Model governance review must assess whether age contributes disproportionate predictive weight. |
| 8 | `Tenure` | Integer | Number of years the customer has maintained an active relationship with the bank. | **Internal** | No direct PII risk. Accessible to internal analytics and data science teams. Standard data quality validation (range checks: 0–10 years) required. | Tenure is a business metric with no direct linkage to a natural person's identity. It presents negligible re-identification risk in isolation. Data quality controls should ensure values fall within expected business ranges. |
| 9 | `Balance` | Float | Current account balance of the customer in the bank's base currency (EUR). | **Confidential** | **Encryption at rest and in transit required.** Access restricted to authorised personnel (Finance, Risk, Data Science under approved model project). Must not appear in plain text in logs, dashboards, or reports accessible to unauthorised staff. Third-party sharing requires a Data Sharing Agreement and pseudonymisation. | Account balance is a financial data point subject to banking secrecy obligations and GDPR financial data protection provisions. Exposure of balance data enables socioeconomic profiling and could be exploited in targeted fraud or social engineering attacks. Strict access controls and encryption are mandatory. |
| 10 | `NumOfProducts` | Integer | Count of distinct bank products (e.g., savings accounts, credit cards, loans) held by the customer. | **Internal** | **Aggregated use only** in external reporting. Internal access permitted for analytics and model development under standard data governance controls. | NumOfProducts is a business metric that does not directly identify a natural person. However, in combination with `Balance` and `CustomerId`, it may contribute to customer profiling. Use in external-facing outputs should be aggregated to prevent individual-level inference. |

---

## Data Lineage Notice

All downstream consumers of this dataset must register their use case in the Enterprise Data Catalogue (EDC) and document the data lineage from source system to consumption layer. Any transformation, masking, or tokenisation applied to PII fields must be captured in the lineage metadata to ensure auditability and support data subject access requests (DSARs) under GDPR Art. 15.

---

## Change Control

Modifications to this data dictionary must be reviewed and approved by the Data Governance Committee (DGC) before publication. All changes are subject to version control and must be logged in the repository change history.

---

*Document Owner: Enterprise Data Governance Team*
*Review Cycle: Quarterly*
*Classification: Internal*
