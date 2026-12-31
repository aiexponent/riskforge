<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/aiexponent/riskforge/main/.github/brand/og-riskforge-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/aiexponent/riskforge/main/.github/brand/og-riskforge-light.png">
    <img src="https://raw.githubusercontent.com/aiexponent/riskforge/main/.github/brand/og-riskforge-dark.png" alt="RiskForge: EU AI Act Article 9 Risk Management System" width="100%"/>
  </picture>
  <h1 align="center">RiskForge</h1>
  <p align="center"><em>EU AI Act Article 9 risk management, as a developer workflow.</em></p>
  <p align="center">
    <a href="https://pypi.org/project/riskforge/"><img src="https://img.shields.io/pypi/v/riskforge.svg?style=flat-square&color=0D5463" alt="PyPI version"></a>
    <a href="https://github.com/aiexponent/riskforge/actions"><img src="https://img.shields.io/github/actions/workflow/status/aiexponent/riskforge/ci.yml?branch=main&style=flat-square&label=CI" alt="CI"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-0D5463.svg?style=flat-square" alt="License: Apache 2.0"></a>
    <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-0D5463.svg?style=flat-square" alt="Python 3.11, 3.12, 3.13"></a>
    <a href="https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689"><img src="https://img.shields.io/badge/EU%20AI%20Act-Article%209-0D5463.svg?style=flat-square" alt="EU AI Act Article 9"></a>
    <a href="#privacy"><img src="https://img.shields.io/badge/telemetry-zero-0B7A4B.svg?style=flat-square" alt="Zero telemetry"></a>
  </p>
</div>

---

> **RiskForge produces structured, hash-chained evidence for the EU AI Act Article 9 risk management system and the description of it that Annex IV point 5 asks for. Apache 2.0, provided AS IS.**
>
> RiskForge turns Article 9 risk management into a developer workflow and writes a Risk Management File whose digest, signatures and audit chain anyone can check. It is an engineering tool that produces evidence; it is **not** a notified body, and its output is not a legal certification.

---

## The Problem

Under the EU AI Act ([Regulation (EU) 2024/1689](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689)), providers of **high-risk AI systems** (Article 6, Annexes I and III) must establish, implement, document and maintain a continuous **Risk Management System (Article 9)** throughout the entire AI lifecycle.

* **Application Dates**: The high-risk requirements and obligations in Chapter III, Sections 1 to 3 (including Article 9) apply from **2 December 2027** for systems under Article 6(2) and Annex III, and from **2 August 2028** for those under Article 6(1) and Annex I (Article 113, third paragraph, point (c), as amended by [Regulation (EU) 2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj/eng), in force since 27 July 2026).
* **Penalties**: breaches of the provider obligations can be fined up to **€15,000,000 or, for an undertaking, 3% of its total worldwide annual turnover for the preceding financial year, whichever is higher** (Article 99(4)); for SMEs, including start-ups, and for small mid-cap enterprises, whichever is lower (Article 99(6) and (6a)).
* **The bottleneck**: Article 9(2) makes risk management a continuous iterative process, run throughout the lifecycle with regular systematic review and updating, and advisory engagements are not built for that pace.

**RiskForge** is built around one question, asked in your terminal or CI/CD pipeline:

> *"How do we assess and mitigate Article 9 risks continuously, and keep evidence of it that an auditor can check, without blocking product velocity?"*

Run through a guided, 37-question assessment across **8 risk dimensions**. RiskForge produces a tamper-evident Risk Management File (JSON, PDF, or Markdown) backed by a SHA-256 hash chain, optional Ed25519 signatures, and cross-references to ISO/IEC 42001 and the NIST AI RMF. It runs offline, with zero telemetry.

Built by [AI Exponent LLC](https://aiexponent.com). Apache 2.0. Runs entirely offline after `pip install`.

---

## Quick Start

```bash
pip install riskforge
```

> [!NOTE]
> **PDF export prerequisites:** PDF generation uses WeasyPrint, which requires underlying system graphical libraries (Pango, Cairo, GDK-PixBuf, libffi):
> - **Debian / Ubuntu:** `sudo apt-get install -y libpango-1.0-0 libpangocairo-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi-dev shared-mime-info`
> - **macOS:** `brew install pango cairo gdk-pixbuf libffi`
> - **Windows:** WSL2 (Ubuntu) is recommended with the Debian/Ubuntu packages above. For native Windows, install the GTK3 runtime libraries.
>
> JSON and Markdown export require no additional system libraries beyond `pip install`.

```bash
# 1. Register your AI system (prints the system id that every later command takes)
riskforge init \
  --name "Loan Scoring Model" \
  --sys-version "2.1" \
  --purpose "Automated credit scoring for retail loan applications." \
  --provider "Acme Financial Services" \
  --category essential_services
```

```bash
# 2. Record your Article 6(2) Annex III self-classification (required before export)
riskforge system classify <system-id> --confirm
```

```bash
# 3. Run the guided 8-dimension risk assessment: 37 questions
riskforge assess <system-id> \
  --assessor-name "Alice Chen" \
  --assessor-role "AI Governance Lead"

# For CI or reproducible fixtures, run it from a YAML answers file. Running it again
# updates the items it created and never adds duplicates:
#   riskforge assess <system-id> -a "Alice Chen" -r "AI Governance Lead" --answers answers.yaml
```

```bash
# 4. Record mitigations and accept residual risk (gate G3 fails until every risk whose
#    residual score is above the appetite threshold is re-scored at or below it, or accepted).
#    Only a control that is in place (--status implemented or verified) can re-score it:
#    a planned control, the default, is recorded and leaves the score as it is.
riskforge risk list <system-id>
riskforge risk mitigate <system-id> <risk-id> \
  -m "Remove postcode feature; add demographic parity monitoring" \
  -c preventive --owner "ML Platform" --status implemented \
  --residual-likelihood 2 --residual-severity 3 \
  --by "Dr. Lena Fischer, AI Governance Lead"
riskforge risk accept <system-id> <risk-id> --rationale "Residual within appetite after controls." \
  --by "Dr. Lena Fischer, AI Governance Lead"

# 5. Derive Article 9(6) to (8) test requirements for knowledge-gap risks and risks scoring 9 or more, and save them
#    on the register (the export carries them; gate G4 warns until every knowledge gap has one)
riskforge tests generate <system-id>

# 6. Check completeness before export (exit 1 if a FAIL gate is unmet)
riskforge validate <system-id>
```

```bash
# 7. Create an Ed25519 signing key once, outside the project (keygen never overwrites a file)
mkdir -p ~/.config/riskforge
riskforge keygen --output ~/.config/riskforge/signing.pem

# 8. Export your Article 9 Risk Management File, signing the JSON
riskforge export <system-id> --format json --output rmf.json --sign ~/.config/riskforge/signing.pem
riskforge export <system-id> --format pdf --output rmf.pdf

# 9. Take a receipt and keep it where the project's editors cannot change it
mkdir -p ~/riskforge-receipts
riskforge receipt <system-id> --output ~/riskforge-receipts/loan-scoring.json

# 10. Verify any time (exit 2 on integrity findings; plain verify misses a log rewritten to match its head file, --receipt catches it up to the receipt)
riskforge verify
riskforge verify --file rmf.json --trusted-key ~/.config/riskforge/signing.pem.pub
riskforge verify --receipt ~/riskforge-receipts/loan-scoring.json
```

<p align="center">
  <img src="https://raw.githubusercontent.com/aiexponent/.github/main/profile/assets/terminals/riskforge-terminal.svg" alt="RiskForge CLI terminal preview: 8-dimension risk assessment" width="100%"/>
</p>

---

## Why RiskForge

| Evaluation Method | Cost | Deterministic / Repeatable? | Offline / Zero-Telemetry? |
| :--- | :--- | :--- | :--- |
| **Big 4 Consulting** | Paid engagement per system | ❌ No (Advisory opinion) | ⚠️ Depends on the engagement |
| **Enterprise GRC Platforms** | Annual license | ⚠️ Partial | ⚠️ Depends on the product and deployment |
| **Internal Spreadsheets** | "Free" | ❌ No (Human error) | ⚠️ Manual |
| **RiskForge** | **Free (Apache 2.0)** | **✅ Yes (Deterministic hash)** | **✅ Yes (100% offline, zero network)** |

---

## System Architecture

RiskForge has four layers with CI-enforced import boundaries (ADR-02):

```mermaid
graph TB
    subgraph UI ["1. Interface Layer"]
        CLI["CLI (Typer)<br/><code>riskforge init / assess / validate / export / verify</code>"]
    end

    subgraph Core ["2. Decoupled Engine Layer"]
        ENG["AuditEngine · RiskEngine · SystemEngine · ValidateEngine<br/>AssessEngine · ExportEngine · TestDerivationEngine"]
    end

    subgraph Persistence ["3. Pluggable Storage Layer"]
        STORE["StorageBackend ABC · FileStore<br/><code>YAML + JSONL · chmod 600/700 · file lock · atomic writes</code>"]
    end

    subgraph Extensibility ["4. Integration Adapters"]
        ADAPT["RAGBenchmarkingAdapter · Ecosystem Adapters<br/><em>Discovered via Python entry_points</em>"]
    end

    CLI -->|"calls engine functions"| ENG
    ENG -->|"reads/writes via StorageBackend ABC"| STORE
    ENG -->|"adapter pattern, no hard imports"| ADAPT

    style UI fill:#F5F4EF,stroke:#E4E2DC,color:#0F1419
    style Core fill:#E6F4F1,stroke:#0D5463,color:#0D5463
    style Persistence fill:#FAF0E6,stroke:#B68A2E,color:#0F1419
    style Extensibility fill:#F5F4EF,stroke:#E4E2DC,color:#0F1419
```

**State on disk:**

```
your-project/
├── riskforge.yaml                     project manifest (chmod 600)
├── .riskforge/                        (chmod 700)
│   ├── audit.jsonl                    append-only hash-chained audit log
│   ├── audit.head.json                sequence number and hash of the last entry
│   ├── audit.lock                     serializes writers across processes
│   ├── txn.json                       exists only while a change is being committed
│   ├── .nodelete                      deletion sentinel
│   └── systems/<system-id>/
│       ├── system.yaml
│       ├── register.yaml
│       └── mitigations.yaml
└── rmf-<id>-<export>.json             exports land where --output says (default: the project directory)
```

Plain YAML plus JSONL: readable by regulators without RiskForge installed, and diff-able in GitHub PRs.

---

## AI Exponent Governance Toolchain

RiskForge is the Article 9 tool in the open-source AI Exponent governance toolchain:

```mermaid
graph LR
    LIT["litmusai<br/><i>(Art. 5 Prohibited AI)</i><br/><code>SARIF / JSON</code>"]
    LCC["license-compliance-checker<br/><i>(Art. 53 GPAI & Models)</i><br/><code>CycloneDX / JSON</code>"]
    RAG["rag-benchmarking<br/><i>(Art. 15 Accuracy & Robustness)</i><br/><code>BenchmarkReport JSON</code>"]
    RF["riskforge<br/><i>(Art. 9 Risk Management)</i><br/><b>Signed rmf.json / PDF</b>"]
    ADA["agentic-document-analyser<br/><i>(Art. 9 / Annex IV)</i><br/><code>Audit Blocks / Layout JSON</code>"]

    LIT -.->|"prohibited practice clearance"| RF
    LCC -.->|"model & training risk"| RF
    RAG -->|"benchmark_report.json"| RF
    RF -->|"rmf.json / rmf.pdf"| ADA

    style RF fill:#E6F4F1,stroke:#0D5463,color:#0D5463,stroke-width:2px
    style LIT fill:#F5F4EF,stroke:#E4E2DC,color:#0F1419
    style LCC fill:#F5F4EF,stroke:#E4E2DC,color:#0F1419
    style RAG fill:#F5F4EF,stroke:#E4E2DC,color:#0F1419
    style ADA fill:#F5F4EF,stroke:#E4E2DC,color:#0F1419
```

All interactions occur via plain JSON artifacts on disk. RiskForge never calls external cloud APIs.

---

## EU AI Act Article 9 Coverage

```mermaid
graph LR
    A9_1["Art. 9(1)<br/>Establish RMS"] --> REG["Register lifecycle<br/>Version history<br/>Audit log"]
    A9_2a["Art. 9(2)(a)<br/>Identify risks"] --> QB["Guided question bank<br/>8 dimensions · 37 questions"]
    A9_2b["Art. 9(2)(b)<br/>Estimate and evaluate risks<br/>(intended use, foreseeable misuse)"] --> PAT["Risk patterns<br/>6 Annex III points, 1 Annex I route"]
    A9_2d_5["Art. 9(2)(d), 9(5)<br/>Risk measures"] --> MIT["Mitigation docs<br/>Vague-detection"]
    A9_6_8["Art. 9(6) to (8)<br/>Testing requirements"] --> TEST["riskforge tests generate<br/>Per-risk metric hints"]
    A9_9["Art. 9(9)<br/>Vulnerable groups"] --> VG["Dedicated questions<br/>Mandatory flag"]
    A9_1D["Art. 9(1)<br/>Documented"] --> AUD["Append-only JSONL<br/>SHA-256 hash chain"]

    style A9_1 fill:#E6F4F1,stroke:#0D5463,color:#0D5463
    style A9_2a fill:#E6F4F1,stroke:#0D5463,color:#0D5463
    style A9_2b fill:#E6F4F1,stroke:#0D5463,color:#0D5463
    style A9_2d_5 fill:#E6F4F1,stroke:#0D5463,color:#0D5463
    style A9_6_8 fill:#E6F4F1,stroke:#0D5463,color:#0D5463
    style A9_9 fill:#E6F4F1,stroke:#0D5463,color:#0D5463
    style A9_1D fill:#E6F4F1,stroke:#0D5463,color:#0D5463
```

Cross-maps to:
* **NIST AI RMF 1.0**: `GOVERN`, `MAP`, `MEASURE`, `MANAGE`
* **ISO/IEC 42001:2023**: Clauses 6.1 and 9.1, and Annex A.6, A.7 and A.9
* **Colorado AI Act**: SB 24-205, repealed and reenacted by SB 26-189 (signed 14 May 2026)
* **Texas Responsible Artificial Intelligence Governance Act**: Texas HB 149 (TRAIGA), in effect since 1 January 2026

---

## Validation Gates

Before every export, `riskforge validate` runs 8 automated gates:

| Gate | Check |
|---|---|
| G1 | All 8 risk dimensions have at least one entry |
| G2 | Article 6(2) Annex III self-classification documented |
| G3 | Every risk whose residual score is above the appetite threshold is re-scored at or below it, or accepted with a rationale |
| G4 | Knowledge gaps have test requirements |
| G5 | System metadata complete |
| G6 | Assessor identity recorded |
| G7 | Risk score distribution plausible (warns if all scores are low) |
| G8 | No vague mitigation language detected |

---

## Interactive Artifact Previews

<details>
  <summary><b>📄 View a starter <code>system.yaml</code></b></summary>

The system record `riskforge init` writes to `.riskforge/systems/<system-id>/system.yaml`,
after `riskforge system classify --confirm`.

```yaml
id: dd19e7ed-1927-4185-beae-a4cb1593ceb0
name: Loan Scoring Model
version: '2.1'
purpose: Automated credit scoring for retail loan applications.
intended_users: []
inputs: []
outputs: []
deployment_context: ''
annex_iii_category: essential_services
annex_iii_self_classification_documented: true
provider_name: Acme Financial Services
provider_contact: ''
created_at: '2026-12-31T14:33:00.962525Z'
schema_version: 1.0.0
```
</details>

<details>
  <summary><b>🔍 View an exported <code>rmf.json</code> (one risk item, schema 1.2.0, signed)</b></summary>

A complete export from a one-risk project, signed with a throwaway key from `riskforge keygen`
and made with `--force` because a real assessment covers all eight dimensions. Its `validation`
block records that: gate G1 is FAIL, so its status is FAIL. Gate G5 warns because the system
description (intended users, inputs, outputs, deployment context, provider contact) is empty.
`tests/contract/test_readme_samples.py` checks that it validates against the schema and that
its digest, signature, chain proof and receipt verify.

```json
{
  "id": "e79978e4-4d0f-41b1-9ce5-daa2348c4cdf",
  "rmf_schema_version": "1.2.0",
  "register": {
    "id": "4f85c616-61dd-4550-833a-383706eb864b",
    "system": {
      "id": "dd19e7ed-1927-4185-beae-a4cb1593ceb0",
      "name": "Loan Scoring Model",
      "version": "2.1",
      "purpose": "Automated credit scoring for retail loan applications.",
      "intended_users": [],
      "inputs": [],
      "outputs": [],
      "deployment_context": "",
      "annex_iii_category": "essential_services",
      "annex_iii_self_classification_documented": true,
      "provider_name": "Acme Financial Services",
      "provider_contact": "",
      "created_at": "2026-12-31T14:33:00.962525Z",
      "schema_version": "1.0.0"
    },
    "items": [
      {
        "id": "fff48185-f435-4fc1-971d-014673b15df2",
        "dimension": "discrimination",
        "title": "Training data not audited for representation imbalance across protected groups",
        "description": "Question DI-001: Has the training dataset been audited for representation imbalances across protected characteristics (gender, ethnicity, age, disability)? Biased training data produces biased outputs. Article 10(2)(f) requires data governance measures to address biases.",
        "source": "question_bank",
        "likelihood": 4,
        "severity": 5,
        "mitigations": [],
        "residual_likelihood": 4,
        "residual_severity": 5,
        "accepted": true,
        "acceptance_rationale": "Residual within appetite after documented controls.",
        "accepted_by": "Alice Chen, AI Governance Lead",
        "identified_at": "2026-12-31T14:33:01.277897Z",
        "article_refs": [
          "Art.10(2)(f)",
          "Art.9(2)(a)"
        ],
        "nist_rmf_refs": [],
        "iso42001_refs": [],
        "nist_rmf_ref": "MEASURE 2.11",
        "iso42001_ref": "Annex A.7",
        "regulatory_status": "settled",
        "knowledge_gap": false,
        "knowledge_gap_reason": "",
        "source_ref": "",
        "tags": [
          "DI-001"
        ],
        "notes": "",
        "risk_score": 20,
        "residual_risk_score": 20,
        "risk_band": "critical",
        "residual_risk_band": "critical"
      }
    ],
    "risk_appetite_threshold": 9,
    "assessor_name": "Alice Chen",
    "assessor_role": "AI Governance Lead",
    "assessment_date": "2026-12-31T14:33:01.283872Z",
    "review_date": "2027-12-31T14:33:01.283872Z",
    "question_bank_version": "1.0.0",
    "schema_version": "1.0.0",
    "test_requirements": [
      {
        "id": "96b6a869-bfa2-500d-8ffd-216cc7fc47e0",
        "risk_item_id": "fff48185-f435-4fc1-971d-014673b15df2",
        "description": "Risk: Training data not audited for representation imbalance across protected groups. Measure: Largest gap between a protected group's share of the training data and its share of the people the system serves. Set the threshold before testing, appropriate to the intended purpose.",
        "metric_type": "representation_gap",
        "threshold_range": "set by the provider before testing",
        "article_ref": "Art.9(8)",
        "nist_rmf_ref": ""
      }
    ]
  },
  "test_requirements": [
    {
      "id": "96b6a869-bfa2-500d-8ffd-216cc7fc47e0",
      "risk_item_id": "fff48185-f435-4fc1-971d-014673b15df2",
      "description": "Risk: Training data not audited for representation imbalance across protected groups. Measure: Largest gap between a protected group's share of the training data and its share of the people the system serves. Set the threshold before testing, appropriate to the intended purpose.",
      "metric_type": "representation_gap",
      "threshold_range": "set by the provider before testing",
      "article_ref": "Art.9(8)",
      "nist_rmf_ref": ""
    }
  ],
  "cross_references": [
    {
      "article_ref": "Art.10(2)(f)",
      "risk_item_ids": [
        "fff48185-f435-4fc1-971d-014673b15df2"
      ],
      "nist_rmf_ref": "MEASURE 2.11",
      "iso42001_ref": "Annex A.7",
      "nist_rmf_refs": [
        "MEASURE 2.11"
      ],
      "iso42001_refs": [
        "Annex A.7"
      ]
    },
    {
      "article_ref": "Art.9(2)(a)",
      "risk_item_ids": [
        "fff48185-f435-4fc1-971d-014673b15df2"
      ],
      "nist_rmf_ref": "MEASURE 2.11",
      "iso42001_ref": "Annex A.7",
      "nist_rmf_refs": [
        "MEASURE 2.11"
      ],
      "iso42001_refs": [
        "Annex A.7"
      ]
    }
  ],
  "generated_at": "2026-12-31T14:33:02.084470Z",
  "sha256_hash": "b0fd25f5287509a439a84313cd6220433faac771fe0f190d957745b5648f1af6",
  "disclosure": "This document was produced using RiskForge v2.1.1, question bank version 1.0.0. It represents the team's documented risk assessment and has not been reviewed by a qualified legal professional. It does not constitute legal advice under the EU AI Act or any other regulation.",
  "validation": {
    "status": "FAIL",
    "gates": [
      {
        "gate_id": "G1",
        "description": "All 8 risk dimensions have entries",
        "status": "FAIL",
        "details": "Missing: data_governance, fundamental_rights, health_safety, human_oversight, privacy, robustness, transparency. Add a risk item for each: `riskforge assess dd19e7ed-1927-4185-beae-a4cb1593ceb0 -a NAME -r ROLE --dimension <dimension>`."
      },
      {
        "gate_id": "G2",
        "description": "Article 6(2) self-classification documented",
        "status": "PASS",
        "details": ""
      },
      {
        "gate_id": "G3",
        "description": "Every risk's residual score at or below the risk-appetite threshold, or accepted",
        "status": "PASS",
        "details": ""
      },
      {
        "gate_id": "G4",
        "description": "Knowledge gaps have test requirements",
        "status": "PASS",
        "details": ""
      },
      {
        "gate_id": "G5",
        "description": "System metadata complete",
        "status": "WARN",
        "details": "The system description has no intended_users, inputs, outputs, deployment_context, provider_contact. Set them with `riskforge system describe`."
      },
      {
        "gate_id": "G6",
        "description": "Assessor identity recorded",
        "status": "PASS",
        "details": ""
      },
      {
        "gate_id": "G7",
        "description": "Risk score distribution plausible",
        "status": "PASS",
        "details": ""
      },
      {
        "gate_id": "G8",
        "description": "No vague mitigations",
        "status": "PASS",
        "details": ""
      }
    ]
  },
  "signoffs": [],
  "signatures": [
    {
      "key_id": "ed25519:ce3703d7c67b5e0b",
      "algorithm": "ed25519",
      "signed_at": "2026-12-31T14:33:02.084957Z",
      "signature": "OJfnh0aa3BnfMHy9EQcwr/Ih17RylBVzcBek/ZR2dSNZ62To00RD0u0Ftk0ZvdIHp8mc451iZ8Cisog726t4Cg=="
    }
  ],
  "public_keys": [
    {
      "key_id": "ed25519:ce3703d7c67b5e0b",
      "algorithm": "ed25519",
      "public_key": "8O3SqmrpxSQRTD+kgVCrjZ/O+zZAfgUlorDHWgvt+5A="
    }
  ],
  "chain_proof": {
    "scope": "project",
    "entries": [
      {
        "seq": 0,
        "event": "system.created",
        "timestamp": "2026-12-31T14:33:00.974880Z",
        "actor": {
          "type": "human",
          "identity": "cli"
        },
        "system_id": "dd19e7ed-1927-4185-beae-a4cb1593ceb0",
        "payload": {
          "name": "Loan Scoring Model",
          "version": "2.1",
          "annex_iii_category": "essential_services"
        },
        "prev_hash": "0000000000",
        "entry_hash": "04ccd90ad953b4db47641caf178be3dc75724af8a5684d057f458839149a5e8d"
      },
      {
        "seq": 1,
        "event": "system.classified",
        "timestamp": "2026-12-31T14:33:01.121072Z",
        "actor": {
          "type": "human",
          "identity": "cli"
        },
        "system_id": "dd19e7ed-1927-4185-beae-a4cb1593ceb0",
        "payload": {
          "annex_iii_self_classification_documented": true,
          "annex_iii_category": "essential_services"
        },
        "prev_hash": "04ccd90ad953b4db47641caf178be3dc75724af8a5684d057f458839149a5e8d",
        "entry_hash": "e46a292218a32bcc9dee5e40e4849534195f9816f265eece404d2e60d2444883"
      },
      {
        "seq": 2,
        "event": "register.created",
        "timestamp": "2026-12-31T14:33:01.285875Z",
        "actor": {
          "type": "human",
          "identity": "Alice Chen"
        },
        "system_id": "dd19e7ed-1927-4185-beae-a4cb1593ceb0",
        "payload": {
          "assessor_name": "Alice Chen",
          "assessor_role": "AI Governance Lead",
          "review_date": "2027-12-31T14:33:01.283872+00:00"
        },
        "prev_hash": "e46a292218a32bcc9dee5e40e4849534195f9816f265eece404d2e60d2444883",
        "entry_hash": "6791d1e6f4c31053482b1e04dc163cd86e692014ca23c4f1432978d1bff24ce8",
        "register_fingerprint": "a65eeba6f53185c3fbc070507c329090f3bb411c94e3e4b4b355f7caf75fd947"
      },
      {
        "seq": 3,
        "event": "risk_item.created",
        "timestamp": "2026-12-31T14:33:01.289469Z",
        "actor": {
          "type": "human",
          "identity": "Alice Chen"
        },
        "system_id": "dd19e7ed-1927-4185-beae-a4cb1593ceb0",
        "payload": {
          "risk_item_id": "fff48185-f435-4fc1-971d-014673b15df2",
          "dimension": "discrimination",
          "score": 20
        },
        "prev_hash": "6791d1e6f4c31053482b1e04dc163cd86e692014ca23c4f1432978d1bff24ce8",
        "entry_hash": "e4fec874cf9409c75e5ddac09d5a5c01a5e6a1dc083c695235de73c5181b1c61",
        "register_fingerprint": "9ea97acd46320abd340052cbabb15f3dc3318177f832c225c95a15fc81e37beb"
      },
      {
        "seq": 4,
        "event": "risk.accepted",
        "timestamp": "2026-12-31T14:33:01.591183Z",
        "actor": {
          "type": "human",
          "identity": "Alice Chen, AI Governance Lead"
        },
        "system_id": "dd19e7ed-1927-4185-beae-a4cb1593ceb0",
        "payload": {
          "risk_item_id": "fff48185-f435-4fc1-971d-014673b15df2",
          "old_accepted": false,
          "rationale_hash": "72e990650636afae",
          "actor": "Alice Chen, AI Governance Lead"
        },
        "prev_hash": "e4fec874cf9409c75e5ddac09d5a5c01a5e6a1dc083c695235de73c5181b1c61",
        "entry_hash": "6b3d91ca4c2812ff48e45d441837b3fcd300bbfcf392a08c58e5183cc88dc977",
        "register_fingerprint": "9833b6a7e5c36c9209b1c5fe5d10bf046c69170157fbda73b1090532c7c0c3a1"
      },
      {
        "seq": 5,
        "event": "tests.generated",
        "timestamp": "2026-12-31T14:33:01.753163Z",
        "actor": {
          "type": "human",
          "identity": "cli"
        },
        "system_id": "dd19e7ed-1927-4185-beae-a4cb1593ceb0",
        "payload": {
          "count": 1,
          "risk_item_ids": [
            "fff48185-f435-4fc1-971d-014673b15df2"
          ]
        },
        "prev_hash": "6b3d91ca4c2812ff48e45d441837b3fcd300bbfcf392a08c58e5183cc88dc977",
        "entry_hash": "eed78d38be620c1d8ef9412b17c2db18343f4fe7a800df65ddae5bb50f390931",
        "register_fingerprint": "36491f2de63f09ef52213a960cf0aca1a8a0e499d57be547394b3304107216a4"
      }
    ]
  },
  "receipt": {
    "receipt_version": "1",
    "system_id": "dd19e7ed-1927-4185-beae-a4cb1593ceb0",
    "seq": 5,
    "entry_hash": "eed78d38be620c1d8ef9412b17c2db18343f4fe7a800df65ddae5bb50f390931",
    "register_fingerprint": "36491f2de63f09ef52213a960cf0aca1a8a0e499d57be547394b3304107216a4",
    "issued_at": "2026-12-31T14:33:02.084734Z",
    "key_id": "ed25519:ce3703d7c67b5e0b",
    "public_key": "8O3SqmrpxSQRTD+kgVCrjZ/O+zZAfgUlorDHWgvt+5A=",
    "signature": "hV9UYxWkwXJjGR5K0ZlTAdfYJJFPZHKP6BHYAzxdfvbc/lBoLMwbJjAbSc45VoWZRWU9+D5qdb4MqXzxMssGAg=="
  }
}
```
</details>

---

## CI/CD Integration & Exit Codes

Add RiskForge to your GitHub Actions pipeline as an automated completeness and integrity check:

```yaml
# .github/workflows/article9-gate.yml
name: EU AI Act Article 9 register checks
on: [pull_request, push]

jobs:
  rmf-gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
      - name: Install RiskForge
        run: pip install riskforge
      - name: Validate Article 9 Gates
        run: riskforge validate <system-id>
      - name: Verify Audit Chain Integrity
        run: riskforge verify --strict
```

This job checks a project committed to the repository. The files in `.riskforge/` hold
your risk assessment, so do this only in a private repository, and never in a public one.

### Exit Code Contract

RiskForge implements deterministic UNIX exit codes for automated CI/CD gating:

| Exit Code | Meaning | CI Behavior |
| :--- | :--- | :--- |
| `0` | **PASS / VALID** | Success: the command succeeded, or what it checked is intact. |
| `1` | **GATE FAILURE** | One or more validation gates failed (unmitigated high risks, missing assessor, unclassified system). Also exits 1: `verify` or `validate` finding a change in progress or unfinished, a command that waited more than 120 seconds for another `riskforge` process to release the project, and an unexpected crash (prints a traceback). |
| `2` | **TAMPER DETECTED** | Integrity failure: the audit chain is corrupt or tampered, a register or system file was changed outside RiskForge, the log was deleted or cut off, or an exported RMF file fails `verify --file` (its digest, a signature, its chain proof or its receipt). `verify` exits 2 (with `--strict`, also on any integrity warning), and every command that changes or exports data exits 2 on such a project without changing it. |
| `3` | **USAGE / INPUT ERROR** | Usage or input error: unknown option or command, missing required option, bad option value, missing or malformed input file, unknown system or risk ID, no project in the directory, no risk register yet, project already exists, `system classify` without `--confirm`, `system describe` without an option, an `export --sign` or `--public-key` value that is not a usable Ed25519 key file, an export output directory that is missing or cannot be written, `verify --strict` with `--file`, a receipt file that is not a receipt, a `--trusted-key` file that is not an Ed25519 public key, a `keygen` or `receipt --output` file that already exists, or interactive `assess` without a terminal. Prints one line saying what to do. |

---

## CLI Command Reference

| Command | Description |
| :--- | :--- |
| `riskforge init` | Create a project and register the AI system; prints the system id. |
| `riskforge system show <id>` | Print the system record. |
| `riskforge system classify <id>` | Document and confirm Article 6(2) Annex III self-classification. |
| `riskforge system describe <id>` | Set the intended users, inputs, outputs, deployment context and provider contact (also `init` options); gate G5 warns while any is empty. |
| `riskforge assess <id>` | Run the interactive 8-dimension guided assessment (supports `--answers`). |
| `riskforge risk mitigate <id> <risk-id> --by NAME` | Document preventive/corrective mitigation controls and re-score residual risk. `--by` (or `RISKFORGE_ACTOR`) names who recorded it; the name is self-declared and not verified. |
| `riskforge risk accept <id> <risk-id> --by NAME` | Formally accept residual risk with documented business/technical rationale. `--by` (or `RISKFORGE_ACTOR`) names who accepted it; the name is self-declared and not verified. |
| `riskforge tests generate <id>` | Generate Article 9(6) to (8) testing requirements for knowledge-gap risks and risks whose inherent score is 9 or more, and save them on the register (exported with the RMF). |
| `riskforge validate <id>` | Execute the 8 completeness and quality gates before report generation. |
| `riskforge export <id>` | Export the Risk Management File to `pdf`, `json`, or `markdown`; `--sign KEY` signs it with an Ed25519 key. |
| `riskforge verify` | Check the project (audit chain, head file, register fingerprints, system files); `--strict` also fails on warnings. |
| `riskforge verify --file rmf.json` | Check one exported file: schema, digest, signatures, sign-offs, chain proof and receipt; `--trusted-key KEY.pub` pins the signer. |
| `riskforge verify --receipt FILE` | Also check that the audit log still holds the entry a receipt names. |
| `riskforge keygen --output KEY` | Create an Ed25519 key pair: `KEY` (mode 600 on Linux and macOS, not encrypted) and `KEY.pub`. |
| `riskforge receipt <id>` | Print or save (`--output FILE`) a receipt for the last audit entry, to keep outside the project. |
| `riskforge diff <id> OLD.json NEW.json` | Show risk items added, removed, and changed between two exports. |
| `riskforge import <id> -a ADAPTER -r REPORT` | Import findings from a rag-benchmarking or TraceForge report. |
| `riskforge risk list <id>` | List the risk items with their scores, bands and acceptance. |
| `riskforge --version` | Print the version, licence and telemetry status. |

---

## Features

| Feature | Detail |
|---|---|
| **Offline-first** | Zero outbound calls after `pip install`, enforced by `pytest-socket` CI gate |
| **Hash-chained audit** | Every change and its audit entry are committed together under a file lock, with a fingerprint of the register; `riskforge verify` exits 2 when the chain, a register or a file was altered, unless the chain and head file were recomputed to match; a receipt catches that for the entries it covers |
| **Signed exports and receipts** | Ed25519 keys from `riskforge keygen`; `verify --file` checks the digest, signatures and chain proof; a receipt kept outside the project catches a rewrite of any entry up to the receipt's entry |
| **Schema-validated exports** | Every export is validated against the bundled RMF schema 1.2.0 (`$id` `https://aiexponent.com/schemas/riskforge/rmf/1.2.0.json`) before it is written |
| **Gate results in the file** | Every export records each validation gate's result in its `validation` block, under the content digest. An export forced past a failing gate says so in the JSON, Markdown and PDF |
| **PDF export** | WeasyPrint + Jinja2, no LibreOffice or `wkhtmltopdf` required |
| **Pattern matching** | 7 pre-built risk patterns, each tied to its high-risk route. Six name the Annex III point they cover: credit scoring (5(b)), recruitment and CV screening (4(a)), remote biometric identification (1(a)), assessment of learning outcomes (3(b)), asylum, visa and residence applications (7(c)), and offending risk assessment (6(d)). One covers medical diagnosis and clinical decision support, high-risk under Art. 6(1) where the AI system is, or is a safety component of, a medical device covered by Annex I that must undergo a third-party conformity assessment |
| **Plugin extensible** | Add question banks, exporters, adapters via `pip install`, no config edit required |
| **Git-friendly state** | YAML + JSONL files, human-readable and diff-able. One writer at a time: merging two branches' audit logs breaks the chain, and `verify` reports it |

---

## Contributing

**The easiest contribution requires zero Python**: edit a YAML file and open a PR.

**Add a question** to an existing dimension:

```yaml
# src/riskforge/_data/question_bank/privacy.yaml
- id: PR-006          # dimension code PR, next free number
  text: "Does the system process special category data under GDPR Article 9?"
  guidance: "Special category data includes data revealing racial or ethnic origin or political opinions, health data, and biometric data processed to uniquely identify a person (GDPR Article 9(1))."
  annex_iii_categories: [essential_services, employment]
  default_likelihood_hint: 3
  default_severity_hint: 5
  article_refs: ["Art.9(2)(a)", "Art.4a(1)"]
  nist_rmf_ref: "MEASURE 2.10"
  iso42001_ref: "Annex A.7"
  regulatory_status: settled
```

**Add a risk pattern**: edit `src/riskforge/_data/patterns/patterns.yaml`.

**Fix a bug or add a feature**: see [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
git clone https://github.com/aiexponent/riskforge
cd riskforge
make dev-setup   # pip install -e ".[dev]" + pre-commit install
make test        # the full suite; all tests must pass
make lint        # ruff check + format
```

---

## Documentation

- [User Guide](docs/user-guide.md): the CLI workflow, answers files, signing, receipts, CI use, and mitigations.
- [Article 9 Mapping](docs/article-9-mapping.md): what RiskForge does and does not do for each part of Article 9, and how the question bank lines up with it.
- [Audit Chain Design](docs/audit-chain-design.md): the hash chain, register fingerprints, signatures, receipts, and their limits.
- [Architecture Decision Records (ADRs)](docs/adr/): design principles, boundaries, and technical decisions.
- [Contributing Guide](CONTRIBUTING.md): how to contribute questions, patterns, and code.

---

## Important Disclaimers

<a name="evidence-status"></a>

### Technical Documentation & Legal Status

> **REGULATORY EVIDENCE GENERATOR, NOT A NOTIFIED BODY**
>
> RiskForge produces documented evidence and audit logs for the EU AI Act Article 9 risk management system, and the description of that system that Annex IV point 5 asks for. It is a technical workflow tool for engineering and governance teams. A complete RiskForge file shows that the risk management steps were documented; it does not show that the AI system complies with Article 9 or any other provision.
>
> **RiskForge does not constitute legal advice and is not a notified body.** Using RiskForge does not replace mandatory third-party conformity assessment where required under Article 43 of the EU AI Act.

---

## Privacy & Zero-Network Guarantee

<a name="privacy"></a>

RiskForge makes **zero outbound network connections** in CLI mode. Your risk registers, architecture descriptions, mitigation plans, and audit logs remain strictly on your local machine.

```
RiskForge v2.1.1 | Apache 2.0 | Zero telemetry | aiexponent.com
```

*Zero-network guarantee enforced in automated CI via `pytest-socket --disable-socket`.*

---

## Releases

| Version | Highlights |
|---|---|
| **[v2.1.1](https://github.com/aiexponent/riskforge/releases/tag/v2.1.1)** | Fixes from the independent review of 2.1.0. `assess --answers` checks the whole file before it writes anything and rejects misspelled keys and unknown question ids; a re-assessment that raises a score withdraws the risk's acceptance; a planned control cannot lower the residual score; an interrupted `assess` says so and exits 1; PDF export without its system libraries gives a one-line error; bank question PR-004 cites Art.10(2)(c); `filelock` is raised for December 2026 advisories. Stricter than 2.1.0 in places: read the upgrade note in the CHANGELOG. |
| [v2.1.0](https://github.com/aiexponent/riskforge/releases/tag/v2.1.0) | Fixes from the independent test of 2.0.0. Every export records each validation gate under its content digest (RMF schema 1.2.0, ADR-05), so an export forced past a failing gate says so in JSON, Markdown and PDF, and each cross-reference lists every NIST AI RMF and ISO/IEC 42001 reference of its risks. Bank risks are titled as risks, and test requirements suggest a metric per question, cite Art.9(8) and leave the threshold to the provider. Knowledge gaps say how they were scored; `system describe` records the system description, and gate G5 warns while it is empty; `RISKFORGE_ACTOR` names the actor of every write command; the review date is whole calendar months after the assessment. RiskForge 2.0.0 cannot read a 1.2.0 file: upgrade every reviewer together. |
| [v2.0.0](https://github.com/aiexponent/riskforge/releases/tag/v2.0.0) | Interactive assess works; verify catches edited registers, cut or deleted logs and deleted files; atomic writes under one project lock; Ed25519 signing, receipts and RMF schema 1.1.0; a styled PDF with the full structure; one-line errors with exit code 3; a supported Python API and storage contract suite. Breaking: GPG signing, the `serve` command and the Docker image are gone. RiskForge 1.x reports a project 2.0.0 has changed as tampered (exit 2), and `verify --file` in 1.1.x reports a 2.0.0 JSON export the same way: upgrade every machine and every reviewer together, do not downgrade, and see the upgrade note in CHANGELOG.md. |
| [v1.1.3](https://github.com/aiexponent/riskforge/releases/tag/v1.1.3) | Resilient dependency ranges, multi-OS CI runner matrix (Ubuntu/macOS) with WeasyPrint test coverage, 5-tool reciprocal ecosystem footer, flat-square badges & Dependabot. |
| [v1.1.2](https://github.com/aiexponent/riskforge/releases/tag/v1.1.2) | Documentation now points at the in-repo guides (full user guide, Article 9 mapping, audit-chain design with diagrams); the PyPI docs link is absolute and a `docs/` index was added. |
| [v1.1.1](https://github.com/aiexponent/riskforge/releases/tag/v1.1.1) | Schema hardening: the mandatory not-legal-advice disclosure is now enforced by the RMF JSON Schema (required, non-empty), not only injected at export. |
| [v1.1.0](https://github.com/aiexponent/riskforge/releases/tag/v1.1.0) | Release-hardening pass: six correctness fixes, O(n) audit append, worked examples with a determinism check, a full user guide, benchmarks, and single-source versioning. |
| [v1.0.0](https://github.com/aiexponent/riskforge/releases/tag/v1.0.0) | First Production/Stable release. Click 8.3 regression fixed; LICENSE realigned to canonical SPDX; scope amended to ship reality (37 questions, 6 patterns); coverage floor 24→55. |
| [v0.1.4](https://github.com/aiexponent/riskforge/releases/tag/v0.1.4) | CI fixes: lint version compat, format alignment, `--sys-version` rename |
| [v0.1.3](https://github.com/aiexponent/riskforge/releases/tag/v0.1.3) | Superseded by v0.1.4 (ruff format alignment) |
| [v0.1.2](https://github.com/aiexponent/riskforge/releases/tag/v0.1.2) | OSS hardening: LICENSE, CONTRIBUTING, SECURITY, issue templates, full integration tests |
| [v0.1.1](https://github.com/aiexponent/riskforge/releases/tag/v0.1.1) | `riskforge assess` fully implemented; PDF exporter fix; audit chain integrity fixes |
| [v0.1.0](https://github.com/aiexponent/riskforge/releases/tag/v0.1.0) | Initial release |

---

## License

[Apache 2.0](LICENSE), free to use, modify, and distribute.

Built by [AI Exponent LLC](https://aiexponent.com), `hello@aiexponent.com`

---

*Part of the AI Exponent open-source AI governance toolchain:*  
[litmusai](https://github.com/aiexponent/litmusai) (Art. 5) · 
[license-compliance-checker](https://github.com/aiexponent/license-compliance-checker) (Art. 53) · 
[rag-benchmarking](https://github.com/aiexponent/rag-benchmarking) (Art. 15) · 
**riskforge** (Art. 9) · 
[agentic-document-analyser](https://github.com/aiexponent/agentic-document-analyser) (Art. 9 / Annex IV)

---

<div align="center">
  <sub>
    <a href="https://aiexponent.com">aiexponent.com</a> ·
    <a href="mailto:hello@aiexponent.com">hello@aiexponent.com</a> ·
    Built in the open · Apache 2.0
  </sub>
</div>
