# Optum Skills Leadership Dashboard

A Streamlit dashboard for workforce and skills analytics using the `Skills Inventory.csv` dataset.

## Overview

This app provides leadership-focused insights for:

- Team composition and  capability coverage
- Skill depth and proficiency distribution
- Tool and cloud technology adoption
- Manager-level and org-level skill views
- Experience, certifications, and training impact
- AI readiness and skill risk indicators

## Project Structure

- `app.py` - Main Streamlit application
- `Skills Inventory.csv` - Source dataset (required)
- `requirements.txt` - Python dependencies
- `Outline.txt` - Supporting notes

## Prerequisites

- Windows PowerShell (or terminal of your choice)
- Python 3.10+ recommended
- Virtual environment in `.venv` (already present in this workspace)

## Setup

1. Open terminal in the project folder:

```powershell
Set-Location "C:\Users\njain121\OneDrive - UHG\Neha\Optum Dashboard"
```

2. Activate virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies (if needed):

```powershell
pip install -r requirements.txt
```

## Run The App

```powershell
python.exe -m streamlit run app.py
```

Or explicitly with the project venv Python:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Then open the local URL shown in the terminal (typically `http://localhost:8501`).

## Data Expectations

The app expects a CSV named `Skills Inventory.csv` in the project root.

Key columns used include:

- `Emp Name`
- `Email ID`
- `SG`
- `Job Title/Designation`
- `Manager/Lead Name`
- `Project Name`
- `Current Role`
- `Capability`
- `Skill Name`
- `Tools`
- `Skill Proficiency Level`
- `Skill Experience(in Yrs)`
- `Name of Certification(s) Completed`
- `Name of Training(s) attended`
- `Last updated(MM/DD/YYYY)`

## Dashboard Sections

1. Team Composition and Coverage
2. Skills Depth and Strength
3. Technology and Tool Landscape
4. Manager and Organization Views
5. Experience and Seniority
6. Certifications and Training ROI
7. AI and Future Readiness
8. Skill Gaps and Risk Indicators
9. Executive Page Guidance

## Chart Guide (What Each Chart Means)

### 1. Team Composition and Coverage

- Role and Capability Distribution (stacked bar):
	- Shows headcount by capability, split by current role.
	- Use it to see whether each capability has a balanced role mix.

- Talent Concentration Treemap:
	- Shows where people are concentrated across capability and role.
	- Bigger blocks mean larger talent pools.

- Grade vs Capability Heatmap:
	- Shows headcount by SG/Grade and capability.
	- Higher intensity means stronger concentration in that grade-capability combination.

### 2. Skills Depth and Strength

- Skill Proficiency Distribution (horizontal stacked bar):
	- Shows how many people are at Beginner, Intermediate, Advanced, and Expert for top skills.
	- Use it to identify skills with strong expert depth vs skills with mostly beginner coverage.

- Capability vs Skill Heatmap:
	- Switchable metric: Average Proficiency or Headcount.
	- Reveals which capabilities are strong in which skills, and whether strength is quality (proficiency) or quantity (headcount).

### 3. Technology and Tool Landscape

- Tools Adoption (Top 20) (bar):
	- Counts unique people using each tool.
	- Helps prioritize support and standardization for commonly used tools.

- Tools Adoption Treemap:
	- Alternative visual of tool adoption share.
	- Quick way to see dominant tools vs long-tail tools.

- Cloud Skill Coverage:
	- Stacked Bar view: proficiency mix by cloud platform (Azure, AWS, GCP).
	- Donut view: overall people distribution across cloud platforms.

### 4. Manager and Organization Views

- Team Skill Radar per Manager:
	- Compares managers across capabilities using average proficiency.
	- Wider radar coverage indicates broader team strength.

- Org Skill Tree (treemap):
	- Hierarchy: Manager -> Capability -> Skill.
	- Shows who owns what skill depth across the org.

### 5. Experience and Seniority

- Experience Distribution (histogram):
	- Shows spread of experience years across filtered population.
	- Useful for seeing concentration of junior vs senior talent.

- Experience Spread by Capability (box plot):
	- Compares median and spread of experience in each capability.
	- Highlights capabilities with wide or narrow seniority bands.

- Experience vs Proficiency (scatter with trendline):
	- Plots years of experience against proficiency levels.
	- Trendline helps validate whether proficiency tends to increase with experience.

### 6. Certifications and Training ROI

- Certification Coverage (bar):
	- Top certifications by number of people.
	- Good for checking certification penetration.

- Certification Mix (donut):
	- Share of certifications among top items.
	- Useful for understanding certification diversity.

- Training Reach vs Skill Growth (bubble chart):
	- X-axis: people trained.
	- Y-axis: average proficiency.
	- Bubble size/color: distinct skill count.
	- Helps identify trainings with broad reach and meaningful skill lift.

### 7. AI and Future Readiness

- AI Skill Maturity Funnel:
	- Shows AI/ML/GenAI population by proficiency stage.
	- Helps detect whether AI capability is mostly foundational or advanced.

- AI vs Core Engineering (combo chart):
	- Bars show people count in AI vs core engineering skills.
	- Line shows average proficiency for each category.
	- Helps leadership judge balance between future-focused and core delivery skills.

### 8. Skill Gaps and Risk Indicators

- Skills With 1-2 Experts (risk bar chart):
	- Identifies potential single points of failure.
	- Skills with very few experts are continuity risk areas.

- Demand vs Supply Gap (interactive bar chart):
	- You edit Required values in the table.
	- Gap = Required - Available.
	- Positive gap means additional capacity is needed.

### 9. Executive Page Guidance

- Top Capability Table:
	- Summarizes top capabilities by headcount.
	- Useful for slide-ready executive snapshots.

## How To Read Metrics Consistently

- Headcount/People values are unique employee counts, not row counts.
- Proficiency scale uses 1 to 4 mapped to Beginner, Intermediate, Advanced, Expert.
- All charts respond to sidebar filters (Manager, Capability, Project, SG/Grade, Last Updated range).

## Troubleshooting

- If activation fails in PowerShell, allow local script execution for current user:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

- If `streamlit` is not found, reinstall dependencies:

```powershell
pip install -r requirements.txt
```

- If data does not load, confirm `Skills Inventory.csv` is in the same folder as `app.py`.

## Notes

- The app uses caching (`@st.cache_data`) to improve performance while interacting with filters.
- Encoding fallbacks are included when loading CSV data.
