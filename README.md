# Internet Measurement & RPKI Routing Analysis

**Python | GraphQL & REST APIs | Internet Routing | Data Analysis | Prefix Matching**


[![Python Tests](https://github.com/riship21/nids-country-reports/actions/workflows/python-tests.yml/badge.svg)](https://github.com/riship21/nids-country-reports/actions/workflows/python-tests.yml)


A collection of Python tools for exploring **Autonomous Systems (ASNs)** by country, comparing their global routing influence, and examining **Resource Public Key Infrastructure (RPKI)** authorization for advertised IP prefixes.

Developed during my 2026 participation in the **CAIDA ESCALATE Internet Measurement and High-Performance Computing training program at UC San Diego**. The Python tools below are separate from my HPC training; this repository does not claim that the analysis runs on a supercomputer.

## What the project does

The repository contains two analysis workflows:

| Workflow | Purpose | Outputs |
| --- | --- | --- |
| **Country Report 1 — ASRank & Hegemony** | Finds top-ranked ASNs associated with a selected country using CAIDA ASRank, then compares their Internet Health Report (IHR) Hegemony values. | Console table with CAIDA rank, customer-cone size, Hegemony score, and country/global Hegemony ranks. |
| **Country Report 2 — RPKI & BGP Prefixes** | Finds a country's top ASNs, retrieves their advertised IP prefixes through RIPEstat, and checks those prefixes against RPKI Validated ROA Payload (VRP) data. | Console summary plus a country-specific CSV of valid, invalid, and unknown authorization classifications. |

### Technical highlights

- **API integration and pagination:** Requests ASN data from CAIDA's GraphQL API and retrieves routing data from public APIs.
- **Data processing:** Combines network rankings, Hegemony measurements, advertised BGP prefixes, and RPKI data.
- **Algorithms:** Uses a radix tree and covering-prefix lookups to match IP prefixes with applicable RPKI VRPs.
- **Validation:** Separates results into `VALID`, `INVALID ASN`, `INVALID LENGTH`, and `UNKNOWN` based on the available VRPs.
- **Repeatable time window:** The RPKI workflow uses the latest complete UTC day and a 14-day BGP window by default; its source allows a historical end date to be configured.

## Repository layout

```text
nids-country-reports/
├── country-report1/
│   ├── main.py               # Run CAIDA ASRank + IHR Hegemony report
│   ├── caida_asn_rank.py     # CAIDA GraphQL queries and pagination
│   ├── ihr_hegemony.py      # IHR Hegemony queries and rankings
│   ├── test-pagination.py   # Diagnostic pagination script
│   └── requirements.txt
└── country-report2/
    └── rpki_lookup.py       # RIPEstat BGP + RPKI VRP analysis
```

## Run locally

Requires **Python 3**, an internet connection, and access to the external data services.

Clone the repository:

```bash
git clone https://github.com/riship21/nids-country-reports.git
cd nids-country-reports
```

Install dependencies:

```bash
python -m pip install -r country-report1/requirements.txt
python -m pip install pandas py-radix
```

### Report 1 — ASRank & Hegemony

```bash
cd country-report1
python main.py
```

Enter a country name or country code at the prompt, such as `United States` or `US`.

### Report 2 — RPKI Prefix Validation

From the repository root:

```bash
cd country-report2
python rpki_lookup.py
```

Enter a country name or code. This workflow downloads historical RPKI data, fetches BGP prefix observations, performs prefix matching, and saves a summary CSV such as `us_rpki_radix_summary.csv` in the working directory.

**Note:** The second workflow may require a sizeable download and time to process external network data. Availability and formats of the data services can change.

## Data sources

- **CAIDA ASRank:** ASN rankings and customer-cone information, queried through the ASRank GraphQL API.
- **Internet Health Report (IHR):** ASN Hegemony measurements used for global and selected-country comparisons.
- **RIPEstat:** Observed BGP prefixes announced by selected ASNs.
- **RIPE RPKI archives:** VRP snapshots used to evaluate route-origin authorization.

## Limitations

- Results depend on the availability, coverage, and timing of external datasets and APIs.
- The rankings are based on selected metrics and do not provide a complete measure of network importance.
- RPKI results indicate whether advertised routes match available origin authorizations; they are **not** a comprehensive assessment of network security or malicious behavior.
- The repository includes a pagination diagnostic script, but **does not yet have a documented automated test suite or CI workflow**. These are future engineering improvements, not completed features.

## Next improvements

- Add repeatable unit tests with mocked API responses for country lookup, pagination, and RPKI validation.
- Create a combined dependency file and clearer command-line options.
- Add a small sanitized sample report and an automated test workflow.

## About

This repository showcases my work with Python, networking APIs, data processing, algorithm design, and routing-security analysis. The project was developed in the context of CAIDA's ESCALATE training program; it is not an official CAIDA software release.
