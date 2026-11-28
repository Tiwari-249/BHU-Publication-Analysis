# BANARAS HINDU UNIVERSITY (BHU)
## INSTITUTIONAL RESEARCH ANALYTICS AND SCIENTOMETRIC INTELLIGENCE PLATFORM
### Scientometric Methodology, Analytical Formulas, and Data Dictionary

---

## 1. Scientometric Methodology and Counting Principles

### 1.1 Multi-Department Counting Governance (Section 3.4)
When a publication involves researchers from multiple BHU departments:
- **Full Counting (Departmental Participation)**:
  Every participating department receives 1 participation credit for the publication:
  Participation_Count(D) = Sum of 1 for all publications involving department D.
- **Fractional Counting**:
  The publication credit is divided equally among the k distinct participating BHU departments:
  Fractional_Count(D) = Sum of (1 / k) for all publications involving department D.
- **University Unique Publication**:
  At the university level, every publication is counted strictly once (1.0), ensuring that university output is never artificially inflated by internal collaboration.

### 1.2 Researcher Impact Indicators
- **h-index within Dataset**:
  A researcher has index h if h of their N papers have at least h citations each, and the other (N - h) papers have <= h citations each.
- **g-index within Dataset**:
  The highest rank g such that the top g articles collectively received at least g^2 citations.

### 1.3 Productivity Analysis (Lotka's Law)
Lotka's law describes the frequency of publication by authors in a given field:
y = C / (x^n)
where x is the number of publications, y is the number of authors with x publications, C is a constant, and n approx 2.
In logarithmic form:
ln(y) = ln(C) - n * ln(x)
Fitted empirically across BHU's 87,971 authors, yielding:
y = 60602.9 / (x^1.91) with R^2 = 0.9846.

### 1.4 Network Analysis and Centrality Metrics
- Degree Centrality: Fraction of nodes connected to a department.
- Weighted Degree (Strength): Sum of edge weights (joint publications).
- Betweenness Centrality: Measure of how often a department lies on the shortest path between other departments.
- Modularity (Q) for Community Detection: Identifies collaborative clusters.

### 1.5 Topic Modeling (Latent Dirichlet Allocation)
- Model: Latent Dirichlet Allocation (LDA) with variational Bayes inference.
- Corpus: 45,001 substantive BHU publications with abstracts and keywords.
- Hyperparameters:
  * Number of topics K = 10.
  * Feature vocabulary: 2,500 terms (min document frequency = 10, max document frequency = 0.60).
  * Max iterations = 15; batch learning; random seed = 42.

---

## 2. Complete Data Dictionary

### 2.1 Original Scopus Metadata Columns (45)

| Column Name | Data Type | Description |
|:---|:---|:---|
| `Authors` | String | Semicolon-separated list of author names |
| `Author full names` | String | Full author names with Scopus Author IDs in parentheses |
| `Author(s) ID` | String | Semicolon-separated Scopus Author IDs |
| `Title` | String | Article / document title |
| `Year` | Integer | Year of publication |
| `Source title` | String | Journal, book, or conference proceeding title |
| `Volume` | String | Volume number |
| `Issue` | String | Issue number |
| `Art. No.` | String | Article number |
| `Page start` | String | Starting page |
| `Page end` | String | Ending page |
| `Cited by` | Numeric | Total Scopus citations at data export |
| `DOI` | String | Digital Object Identifier |
| `Link` | String | Scopus record URL link |
| `Affiliations` | String | Semicolon-separated institutional affiliation strings |
| `Authors with affiliations`| String | Author-specific affiliation mappings |
| `Abstract` | Text | Full publication abstract text |
| `Author Keywords` | Text | Author-assigned keywords |
| `Index Keywords` | Text | Scopus controlled indexing keywords |
| `Funding Details` | Text | Sponsoring and funding agencies |
| `References` | Text | Cited references list |
| `Document Type` | String | Scopus document classification (Article, Review, etc.) |
| `Open Access` | String | Open Access publishing status |
| `EID` | String | Unique Scopus Electronic Identifier |

### 2.2 Derived Analytical Variables (12)

| Variable Name | Data Type | Description |
|:---|:---|:---|
| `Original_Record_ID` | String | Unique immutable primary key (`BHU_REC_00001` to `48676`) |
| `Source_Dataset` | String | Source CSV filename provenance |
| `Dataset_Period` | String | Historical period partition (`1903-2012`, `2013-2022`, `2023-2027`) |
| `Publication_Year` | Integer | Cleaned 4-digit publication year (1903 to 2027) |
| `Original_Publication_Title`| String | Verbatim raw title |
| `Standardised_Publication_Title` | String | Alphanumeric lowercased title for deduplication |
| `Duplicate_Group_ID` | String | Cluster identifier for duplicate records (`DUP_GRP_0001`+) |
| `Duplicate_Status` | String | Categorization: `Unique`, `Duplicate_Primary`, `Duplicate_Secondary` |
| `Metadata_Completeness_Status` | String | Completeness rating: Complete (5/5), Substantial, Partial |
| `Mapped_Departments` | Text | Semicolon-separated list of identified BHU departments |
| `Mapped_Institutes` | Text | Semicolon-separated list of identified BHU institutes |
| `Collaboration_Type` | String | Classification: Single Dept, Interdepartmental, International, etc. |
