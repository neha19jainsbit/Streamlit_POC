import re
from datetime import date

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


st.set_page_config(page_title="Skills Leadership Dashboard", layout="wide")


PROFICIENCY_LABELS = {
    1: "Beginner",
    2: "Intermediate",
    3: "Advanced",
    4: "Expert",
}

AI_KEYWORDS = ["ai", "genai", "ml", "machine learning", "llm", "agentic"]
CORE_ENGINEERING_KEYWORDS = [
    "java",
    "python",
    "sql",
    "angular",
    "react",
    "testing",
    "devops",
    "spark",
    "snowflake",
    "aws",
    "azure",
    "gcp",
]


def clean_text(value):
    if pd.isna(value):
        return ""
    text = str(value).strip()
    text = text.replace("\uFFFD", "")
    return text


def split_multi_value(text):
    cleaned = clean_text(text)
    if not cleaned:
        return []
    parts = re.split(r"[,;/|\\n]+", cleaned)
    return [p.strip() for p in parts if p and p.strip()]


def parse_proficiency(text):
    text = clean_text(text)
    if not text:
        return np.nan
    match = re.search(r"([1-4])", text)
    if match:
        return int(match.group(1))

    lower = text.lower()
    if "begin" in lower:
        return 1
    if "inter" in lower:
        return 2
    if "advan" in lower:
        return 3
    if "expert" in lower:
        return 4
    return np.nan


def parse_years(value):
    text = clean_text(value)
    if not text:
        return np.nan
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if match:
        return float(match.group(1))
    return np.nan


@st.cache_data
def load_data(path):
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            df = pd.read_csv(path, encoding=enc)
            break
        except (UnicodeDecodeError, ValueError):
            continue
    else:
        df = pd.read_csv(path, encoding="utf-8", errors="replace")
    df.columns = [c.strip() for c in df.columns]

    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].map(clean_text)

    df["EmployeeKey"] = np.where(
        df["Email ID"].str.len() > 0,
        df["Email ID"].str.lower(),
        df["Emp Name"].str.lower(),
    )
    df["ProficiencyNum"] = df["Skill Proficiency Level"].map(parse_proficiency)
    df["ProficiencyLabel"] = df["ProficiencyNum"].map(PROFICIENCY_LABELS)
    df["ExperienceYears"] = df["Skill Experience(in Yrs)"].map(parse_years)

    df["LastUpdated"] = pd.to_datetime(
        df["Last updated(MM/DD/YYYY)"], format="%m/%d/%Y", errors="coerce"
    )

    employee_cols = [
        "EmployeeKey",
        "Emp Name",
        "Email ID",
        "SG",
        "Job Title/Designation",
        "Manager/Lead Name",
        "Project Name",
        "Current Role",
        "Capability",
        "LastUpdated",
    ]

    employees = (
        df[employee_cols]
        .sort_values("LastUpdated")
        .drop_duplicates(subset=["EmployeeKey", "Capability", "Current Role", "Project Name"], keep="last")
    )

    # One row per employee for org-level stats.
    employee_master = (
        df[[
            "EmployeeKey",
            "Emp Name",
            "Email ID",
            "SG",
            "Job Title/Designation",
            "Manager/Lead Name",
            "Project Name",
            "Current Role",
            "Capability",
            "LastUpdated",
        ]]
        .sort_values("LastUpdated")
        .drop_duplicates(subset=["EmployeeKey"], keep="last")
    )

    skill_level = (
        df[[
            "EmployeeKey",
            "Emp Name",
            "Manager/Lead Name",
            "Project Name",
            "Capability",
            "Skill Name",
            "Tools",
            "ProficiencyNum",
            "ProficiencyLabel",
            "ExperienceYears",
            "Name of Certification(s) Completed",
            "Name of Training(s) attended",
            "LastUpdated",
        ]]
        .copy()
    )

    return df, employees, employee_master, skill_level


@st.cache_data
def explode_column(df, source_col, new_col):
    out = df.copy()
    out[new_col] = out[source_col].map(split_multi_value)
    out = out.explode(new_col)
    out[new_col] = out[new_col].fillna("").astype(str).str.strip()
    out = out[out[new_col] != ""]
    return out


def filter_data(employee_master, skill_level):
    st.sidebar.header("Filters")

    managers = sorted([m for m in employee_master["Manager/Lead Name"].dropna().unique() if m])
    capabilities = sorted([c for c in employee_master["Capability"].dropna().unique() if c])
    projects = sorted([p for p in employee_master["Project Name"].dropna().unique() if p])
    grades = sorted([str(g) for g in employee_master["SG"].dropna().unique() if str(g).strip()])

    sel_managers = st.sidebar.multiselect("Manager", managers)
    sel_capabilities = st.sidebar.multiselect("Capability", capabilities)
    sel_projects = st.sidebar.multiselect("Project", projects)
    sel_grades = st.sidebar.multiselect("SG / Grade", grades)

    min_date = employee_master["LastUpdated"].min()
    max_date = employee_master["LastUpdated"].max()

    if pd.notna(min_date) and pd.notna(max_date):
        date_range = st.sidebar.date_input(
            "Last Updated Range",
            value=(min_date.date(), max_date.date()),
            min_value=min_date.date(),
            max_value=max_date.date(),
        )
    else:
        date_range = None

    mask = pd.Series(True, index=employee_master.index)

    if sel_managers:
        mask &= employee_master["Manager/Lead Name"].isin(sel_managers)
    if sel_capabilities:
        mask &= employee_master["Capability"].isin(sel_capabilities)
    if sel_projects:
        mask &= employee_master["Project Name"].isin(sel_projects)
    if sel_grades:
        mask &= employee_master["SG"].astype(str).isin(sel_grades)

    if date_range and len(date_range) == 2:
        start_date = pd.to_datetime(date_range[0])
        end_date = pd.to_datetime(date_range[1])
        mask &= employee_master["LastUpdated"].between(start_date, end_date, inclusive="both")

    filtered_employees = employee_master[mask].copy()
    keep_keys = set(filtered_employees["EmployeeKey"].unique())
    filtered_skills = skill_level[skill_level["EmployeeKey"].isin(keep_keys)].copy()

    return filtered_employees, filtered_skills


def add_header_metrics(filtered_employees, filtered_skills):
    total_headcount = filtered_employees["EmployeeKey"].nunique()
    total_skills = filtered_skills["Skill Name"].replace("", np.nan).dropna().nunique()
    total_capabilities = filtered_employees["Capability"].replace("", np.nan).dropna().nunique()

    ai_rows = filtered_skills[
        filtered_skills["Skill Name"].str.lower().str.contains("|".join(AI_KEYWORDS), na=False)
    ]
    ai_people = ai_rows["EmployeeKey"].nunique()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Headcount", total_headcount)
    c2.metric("Unique Skills", total_skills)
    c3.metric("Capabilities", total_capabilities)
    c4.metric("AI/ML Skilled Employees", ai_people)


def section_team_composition(filtered_employees):
    st.subheader("1. Team Composition and Coverage")

    role_cap = (
        filtered_employees.groupby(["Capability", "Current Role"], as_index=False)["EmployeeKey"]
        .nunique()
        .rename(columns={"EmployeeKey": "Headcount"})
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            role_cap,
            x="Capability",
            y="Headcount",
            color="Current Role",
            title="Role and Capability Distribution",
        )
        fig.update_layout(xaxis_title="Capability", yaxis_title="Headcount")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        tree_df = role_cap.copy()
        fig = px.treemap(
            tree_df,
            path=["Capability", "Current Role"],
            values="Headcount",
            title="Talent Concentration Treemap",
        )
        st.plotly_chart(fig, use_container_width=True)

    st.caption("Leadership prompt: Where is talent concentrated across delivery, strategy, and innovation roles?")

    st.markdown("#### 1.2 Grade vs Role Matrix")
    grade_role = (
        filtered_employees.groupby(["SG", "Capability"], as_index=False)["EmployeeKey"]
        .nunique()
        .rename(columns={"EmployeeKey": "Headcount"})
    )

    heat = grade_role.pivot_table(index="SG", columns="Capability", values="Headcount", fill_value=0)
    if not heat.empty:
        fig = px.imshow(
            heat,
            labels=dict(x="Capability", y="SG / Grade", color="Headcount"),
            title="Grade vs Capability Heatmap",
            aspect="auto",
        )
        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(heat, use_container_width=True)


def section_skills_depth(filtered_skills):
    st.subheader("2. Skills Depth and Strength")

    top_n = st.slider("Top skills to display", min_value=10, max_value=40, value=20, step=5)

    base = filtered_skills[filtered_skills["Skill Name"] != ""].copy()
    skill_order = base.groupby("Skill Name")["EmployeeKey"].nunique().sort_values(ascending=False)
    top_skills = skill_order.head(top_n).index.tolist()

    prof = base[base["Skill Name"].isin(top_skills)].copy()
    prof = (
        prof.groupby(["Skill Name", "ProficiencyLabel"], as_index=False)["EmployeeKey"]
        .nunique()
        .rename(columns={"EmployeeKey": "People"})
    )

    prof["ProficiencyLabel"] = pd.Categorical(
        prof["ProficiencyLabel"],
        categories=["Beginner", "Intermediate", "Advanced", "Expert"],
        ordered=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            prof,
            x="People",
            y="Skill Name",
            color="ProficiencyLabel",
            orientation="h",
            title="Skill Proficiency Distribution",
            category_orders={"Skill Name": top_skills[::-1]},
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        mode = st.radio(
            "Heatmap metric",
            ["Average Proficiency", "Headcount"],
            horizontal=True,
            key="skills_heat_mode",
        )

        if mode == "Average Proficiency":
            hm = (
                base.groupby(["Capability", "Skill Name"], as_index=False)["ProficiencyNum"]
                .mean()
                .rename(columns={"ProficiencyNum": "Metric"})
            )
            label = "Avg Proficiency"
        else:
            hm = (
                base.groupby(["Capability", "Skill Name"], as_index=False)["EmployeeKey"]
                .nunique()
                .rename(columns={"EmployeeKey": "Metric"})
            )
            label = "Headcount"

        top_heat_skills = (
            hm.groupby("Skill Name")["Metric"].sum().sort_values(ascending=False).head(20).index
        )
        hm = hm[hm["Skill Name"].isin(top_heat_skills)]

        pivot = hm.pivot_table(index="Capability", columns="Skill Name", values="Metric", fill_value=0)
        if not pivot.empty:
            fig = px.imshow(
                pivot,
                labels={"x": "Skill", "y": "Capability", "color": label},
                title="Capability vs Skill Heatmap",
                aspect="auto",
            )
            st.plotly_chart(fig, use_container_width=True)


def section_tools_and_cloud(filtered_skills):
    st.subheader("3. Technology and Tool Landscape")

    tools_df = explode_column(filtered_skills, "Tools", "Tool")
    if tools_df.empty:
        st.info("No tool data available in current filter selection.")
        return

    tool_counts = (
        tools_df.groupby("Tool", as_index=False)["EmployeeKey"]
        .nunique()
        .rename(columns={"EmployeeKey": "People"})
        .sort_values("People", ascending=False)
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            tool_counts.head(20),
            x="Tool",
            y="People",
            title="Tools Adoption (Top 20)",
        )
        fig.update_layout(xaxis_tickangle=-35)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.treemap(tool_counts.head(30), path=["Tool"], values="People", title="Tools Adoption Treemap")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### 3.2 Cloud Skill Coverage")

    cloud_map = {
        "Azure": r"azure",
        "AWS": r"aws",
        "GCP": r"gcp|google cloud",
    }

    cloud_rows = []
    for cloud, pattern in cloud_map.items():
        subset = filtered_skills[
            filtered_skills["Skill Name"].str.lower().str.contains(pattern, na=False)
            | filtered_skills["Tools"].str.lower().str.contains(pattern, na=False)
        ]
        if subset.empty:
            continue
        grouped = (
            subset.groupby("ProficiencyLabel", as_index=False)["EmployeeKey"]
            .nunique()
            .rename(columns={"EmployeeKey": "People"})
        )
        grouped["Cloud"] = cloud
        cloud_rows.append(grouped)

    if cloud_rows:
        cloud_df = pd.concat(cloud_rows, ignore_index=True)
        cloud_df["ProficiencyLabel"] = pd.Categorical(
            cloud_df["ProficiencyLabel"],
            categories=["Beginner", "Intermediate", "Advanced", "Expert"],
            ordered=True,
        )

        vis = st.radio("Cloud view", ["Stacked Bar", "Donut"], horizontal=True, key="cloud_view")
        if vis == "Stacked Bar":
            fig = px.bar(cloud_df, x="Cloud", y="People", color="ProficiencyLabel", title="Cloud Skill Coverage")
        else:
            cloud_total = cloud_df.groupby("Cloud", as_index=False)["People"].sum()
            fig = px.pie(cloud_total, names="Cloud", values="People", hole=0.45, title="Cloud Distribution")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No cloud-related skills/tools detected in current filter selection.")


def section_manager_org(filtered_skills):
    st.subheader("4. Manager and Organization Views")

    st.markdown("#### 4.1 Team Skill Radar per Manager")

    managers = sorted([m for m in filtered_skills["Manager/Lead Name"].dropna().unique() if m])
    if managers:
        selected = st.multiselect("Select manager(s) for radar", managers, default=managers[: min(3, len(managers))])
        if selected:
            radar_df = filtered_skills[
                filtered_skills["Manager/Lead Name"].isin(selected) & filtered_skills["Capability"].ne("")
            ]
            radar_df = (
                radar_df.groupby(["Manager/Lead Name", "Capability"], as_index=False)["ProficiencyNum"]
                .mean()
                .rename(columns={"ProficiencyNum": "AvgProficiency"})
            )

            top_caps = (
                radar_df.groupby("Capability")["AvgProficiency"].count().sort_values(ascending=False).head(8).index
            )
            radar_df = radar_df[radar_df["Capability"].isin(top_caps)]

            fig = go.Figure()
            for m in selected:
                mdf = radar_df[radar_df["Manager/Lead Name"] == m]
                fig.add_trace(
                    go.Scatterpolar(
                        r=mdf["AvgProficiency"],
                        theta=mdf["Capability"],
                        fill="toself",
                        name=m,
                    )
                )
            fig.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 4])),
                title="Average Skill Strength by Capability",
            )
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### 4.2 Org Skill Tree")
    org_tree = (
        filtered_skills[filtered_skills["Skill Name"] != ""]
        .groupby(["Manager/Lead Name", "Capability", "Skill Name"], as_index=False)["EmployeeKey"]
        .nunique()
        .rename(columns={"EmployeeKey": "People"})
    )
    if not org_tree.empty:
        fig = px.treemap(
            org_tree,
            path=["Manager/Lead Name", "Capability", "Skill Name"],
            values="People",
            title="Skill Ownership Tree (Manager -> Capability -> Skill)",
        )
        st.plotly_chart(fig, use_container_width=True)


def section_experience(filtered_skills):
    st.subheader("5. Experience and Seniority")

    exp_df = filtered_skills.dropna(subset=["ExperienceYears"]).copy()
    if exp_df.empty:
        st.info("No experience data available in current filter selection.")
        return

    col1, col2 = st.columns(2)
    with col1:
        fig = px.histogram(
            exp_df,
            x="ExperienceYears",
            nbins=20,
            title="Experience Distribution",
            color="Capability",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        top_caps = exp_df["Capability"].value_counts().head(8).index
        fig = px.box(
            exp_df[exp_df["Capability"].isin(top_caps)],
            x="Capability",
            y="ExperienceYears",
            title="Experience Spread by Capability",
        )
        fig.update_layout(xaxis_tickangle=-35)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### 5.2 Proficiency vs Experience Scatter")
    scatter = exp_df.dropna(subset=["ProficiencyNum"])
    fig = px.scatter(
        scatter,
        x="ExperienceYears",
        y="ProficiencyNum",
        color="Capability",
        hover_data=["Emp Name", "Skill Name", "Manager/Lead Name"],
        trendline="ols",
        title="Experience vs Proficiency",
    )
    fig.update_yaxes(tickvals=[1, 2, 3, 4], ticktext=["Beginner", "Intermediate", "Advanced", "Expert"])
    st.plotly_chart(fig, use_container_width=True)


def section_certifications_training(filtered_skills):
    st.subheader("6. Certifications and Training ROI")

    cert_df = explode_column(filtered_skills, "Name of Certification(s) Completed", "Certification")
    if not cert_df.empty:
        cert_counts = (
            cert_df.groupby("Certification", as_index=False)["EmployeeKey"]
            .nunique()
            .rename(columns={"EmployeeKey": "People"})
            .sort_values("People", ascending=False)
        )

        col1, col2 = st.columns(2)
        with col1:
            fig = px.bar(cert_counts.head(20), x="Certification", y="People", title="Certification Coverage")
            fig.update_layout(xaxis_tickangle=-35)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.pie(
                cert_counts.head(12),
                names="Certification",
                values="People",
                hole=0.45,
                title="Certification Mix",
            )
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### 6.2 Training vs Skill Growth")
    train_df = explode_column(filtered_skills, "Name of Training(s) attended", "Training")
    if train_df.empty:
        st.info("No training data available in current filter selection.")
        return

    bubble = (
        train_df.groupby("Training", as_index=False)
        .agg(
            AvgProficiency=("ProficiencyNum", "mean"),
            SkillCount=("Skill Name", lambda s: s.replace("", np.nan).dropna().nunique()),
            People=("EmployeeKey", "nunique"),
        )
        .sort_values("People", ascending=False)
        .head(20)
    )

    fig = px.scatter(
        bubble,
        x="People",
        y="AvgProficiency",
        size="SkillCount",
        color="SkillCount",
        hover_name="Training",
        title="Training Reach vs Skill Growth",
    )
    fig.update_yaxes(range=[0, 4.2])
    st.plotly_chart(fig, use_container_width=True)


def section_ai_future(filtered_skills):
    st.subheader("7. AI and Future Readiness")

    ai_df = filtered_skills[
        filtered_skills["Skill Name"].str.lower().str.contains("|".join(AI_KEYWORDS), na=False)
        | filtered_skills["Tools"].str.lower().str.contains("|".join(AI_KEYWORDS), na=False)
    ].copy()

    if ai_df.empty:
        st.info("No AI/ML/GenAI skills found in current filter selection.")
        return

    st.markdown("#### 7.1 AI Skill Maturity Funnel")
    funnel = (
        ai_df.groupby("ProficiencyLabel", as_index=False)["EmployeeKey"]
        .nunique()
        .rename(columns={"EmployeeKey": "People"})
    )
    funnel["ProficiencyLabel"] = pd.Categorical(
        funnel["ProficiencyLabel"],
        categories=["Beginner", "Intermediate", "Advanced", "Expert"],
        ordered=True,
    )
    funnel = funnel.sort_values("ProficiencyLabel")

    fig = go.Figure(go.Funnel(y=funnel["ProficiencyLabel"], x=funnel["People"]))
    fig.update_layout(title="AI Maturity Funnel")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### 7.2 AI vs Core Engineering Balance")
    ai_people = ai_df["EmployeeKey"].nunique()
    core_df = filtered_skills[
        filtered_skills["Skill Name"].str.lower().str.contains("|".join(CORE_ENGINEERING_KEYWORDS), na=False)
    ]
    core_people = core_df["EmployeeKey"].nunique()

    mix = pd.DataFrame(
        {
            "Category": ["AI/ML/GenAI", "Core Engineering"],
            "People": [ai_people, core_people],
            "Avg Proficiency": [ai_df["ProficiencyNum"].mean(), core_df["ProficiencyNum"].mean()],
        }
    )

    fig = go.Figure()
    fig.add_trace(go.Bar(x=mix["Category"], y=mix["People"], name="People", yaxis="y1"))
    fig.add_trace(
        go.Scatter(
            x=mix["Category"],
            y=mix["Avg Proficiency"],
            mode="lines+markers",
            name="Avg Proficiency",
            yaxis="y2",
        )
    )
    fig.update_layout(
        title="AI vs Core Engineering",
        yaxis=dict(title="People"),
        yaxis2=dict(title="Avg Proficiency", overlaying="y", side="right", range=[0, 4.2]),
    )
    st.plotly_chart(fig, use_container_width=True)


def section_risk(filtered_skills):
    st.subheader("8. Skill Gaps and Risk Indicators")

    st.markdown("#### 8.1 Single Point of Failure Skills")
    experts = filtered_skills[(filtered_skills["ProficiencyNum"] >= 4) & (filtered_skills["Skill Name"] != "")]
    risk = (
        experts.groupby("Skill Name", as_index=False)["EmployeeKey"]
        .nunique()
        .rename(columns={"EmployeeKey": "ExpertCount"})
    )
    risk = risk[risk["ExpertCount"] <= 2].sort_values("ExpertCount", ascending=True)

    if risk.empty:
        st.success("No single-point-of-failure expert skills found in current filters.")
    else:
        fig = px.bar(
            risk.head(30),
            x="Skill Name",
            y="ExpertCount",
            color="ExpertCount",
            color_continuous_scale="Reds",
            title="Skills With 1-2 Experts",
        )
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### 8.2 Demand vs Supply (Interactive Input)")
    supply = (
        filtered_skills[filtered_skills["Skill Name"] != ""]
        .groupby("Skill Name", as_index=False)["EmployeeKey"]
        .nunique()
        .rename(columns={"EmployeeKey": "Available"})
        .sort_values("Available", ascending=False)
        .head(20)
    )

    demand_table = supply.copy()
    demand_table["Required"] = demand_table["Available"]

    edited = st.data_editor(
        demand_table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Skill Name": st.column_config.TextColumn(disabled=True),
            "Available": st.column_config.NumberColumn(disabled=True),
            "Required": st.column_config.NumberColumn(min_value=0, step=1),
        },
        key="demand_supply_editor",
    )

    edited["Gap"] = edited["Required"] - edited["Available"]
    fig = px.bar(
        edited,
        x="Skill Name",
        y="Gap",
        color="Gap",
        color_continuous_scale="RdYlGn_r",
        title="Demand vs Supply Gap (Positive = Need More Capacity)",
    )
    fig.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig, use_container_width=True)


def section_exec_page_guidance(filtered_employees, filtered_skills):
    st.subheader("9. Executive Page Guidance")
    st.markdown(
        """
- Page 1 Executive Snapshot: headcount, capability mix, top skills heatmap, cloud and AI readiness.
- Page 2 Depth and Risk: proficiency distribution, single-point-of-failure skills, experience spread.
- Page 3 Manager and Growth: manager radar, certifications and training, succession and dependency signals.
        """
    )

    top_cap = (
        filtered_employees.groupby("Capability")["EmployeeKey"]
        .nunique()
        .sort_values(ascending=False)
        .head(8)
        .reset_index(name="Headcount")
    )
    st.dataframe(top_cap, use_container_width=True)


def main():
    st.title("Team Skills Leadership Dashboard")
    st.write("Interactive insights from Skills Inventory for workforce planning, risk management, and future readiness.")

    csv_path = "Skills Inventory.csv"
    try:
        _, _, employee_master, skill_level = load_data(csv_path)
    except FileNotFoundError:
        st.error("Skills Inventory.csv not found in current folder.")
        st.stop()

    filtered_employees, filtered_skills = filter_data(employee_master, skill_level)

    add_header_metrics(filtered_employees, filtered_skills)

    if filtered_employees.empty:
        st.warning("No records match current filters.")
        st.stop()

    section_team_composition(filtered_employees)
    section_skills_depth(filtered_skills)
    section_tools_and_cloud(filtered_skills)
    section_manager_org(filtered_skills)
    section_experience(filtered_skills)
    section_certifications_training(filtered_skills)
    section_ai_future(filtered_skills)
    section_risk(filtered_skills)
    section_exec_page_guidance(filtered_employees, filtered_skills)


if __name__ == "__main__":
    main()
