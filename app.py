import streamlit as st
import pandas as pd
from pathlib import Path
import plotly.express as px
import hashlib
import inspect

# Workaround: some ReportLab builds call hashlib.md5(..., usedforsecurity=False)
# which Python/OpenSSL builds prior to newer versions may not accept.
# Detect and wrap md5 to safely ignore that kwarg when absent. This must run
# before ReportLab is imported so ReportLab picks up the wrapped function.
try:
    if 'usedforsecurity' not in inspect.signature(hashlib.md5).parameters:
        _orig_md5 = hashlib.md5
        def _md5_with_usedforsecurity(*args, kwargs):
            kwargs.pop('usedforsecurity', None)
            return _orig_md5(*args, **kwargs)
        hashlib.md5 = _md5_with_usedforsecurity
except Exception:
    pass

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
import io
from streamlit.web.server import Server

def get_server_url():
    try:
        server = Server.get_current()
        if server:
            return f"http://{server.address}:{server.port}"
    except:
        pass
    return "http://localhost:8501"

# ======================================================
# PAGE CONFIGURATION
# ======================================================
st.set_page_config(
    page_title="Global Mortality Analytics Dashboard",
    layout="wide",
    page_icon="🌍"
)

# ======================================================
# LOAD DATA
# ======================================================
@st.cache_data
def load_data():
    filename = "IHME_GBD_2010_MORTALITY_AGE_SPECIFIC_BY_COUNTRY_1970_2010.csv"
    data_path = Path(__file__).resolve().parent / "Data" / filename
    if not data_path.exists():
        st.error(f"Data file not found: {data_path}. Please place the CSV in the dashboard/Data folder.")
        raise FileNotFoundError(f"Data file not found: {data_path}")

    df = pd.read_csv(data_path)
    # Clean number columns safely
    df["Number of Deaths"] = (
        df["Number of Deaths"].astype(str).str.replace(",", "", regex=False).replace("", "0").astype(float)
    )
    df["Death Rate Per 100,000"] = (
        df["Death Rate Per 100,000"].astype(str).str.replace(",", "", regex=False).replace("", "0").astype(float)
    )
    return df

df = load_data()

# ======================================================
# SIDEBAR NAVIGATION
# ======================================================
st.sidebar.title("📌 Navigation Panel")
menu = st.sidebar.radio(
    "Select Section",
    ["Home", "Dashboard", "Help"]
)

# ======================================================
# HOME PAGE
if menu == "Home":
    st.title("🌍 Global Age-Specific Mortality Dashboard (1970–2010)")

    st.markdown("### 📖 Project Description")
    st.markdown("This interactive dashboard presents global, regional, and national age-specific mortality trends using IHME GBD data (1970–2010).")

    st.markdown("### 📊 About the Dataset")
    st.markdown("Contains age-specific mortality data for 1970–2010 across multiple countries")

    st.markdown("### Ethiopia-Focused Data Story")

    # Key Statistics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🌍 Countries", df['Country Name'].nunique())
    with col2:
        st.metric("📅 Years Covered", f"{int(df['Year'].min())}–{int(df['Year'].max())}")
    with col3:
        st.metric("📊 Total Records", f"{len(df):,}")
    with col4:
        st.metric("💀 Total Deaths", f"{int(df['Number of Deaths'].sum()):,}")

    st.markdown("#### Data Preview")
    st.dataframe(df.head(10))

    st.markdown("### 🎯 Key Goals")
    st.markdown("- Understand long-term mortality trends")
    st.markdown("- Compare regions and countries")
    st.markdown("- Identify vulnerable age groups")
    st.markdown("- Support evidence-based public health decisions")

    st.markdown("### 🧰 Technologies")
    st.markdown("- Python, Streamlit, Plotly, Pandas")

    st.markdown("### 🌐 Local Access")
    st.markdown("Access the dashboard at http://localhost:8501")

    st.markdown("### 🧠 Data Story")
    st.markdown("- **Past**: Major global mortality declines from 1970-2010")
    st.markdown("- **Present (2010)**: Focus on older age groups and regional disparities")
    st.markdown("- **Future**: Continued progress through healthcare investments")

    st.markdown("### 🏴 Ethiopia-Focused Data Story")

    # Ethiopia Data Story Computations
    # Define African countries (subset for regional comparison)
    african_countries = [
        'Ethiopia', 'Kenya', 'Tanzania', 'Uganda', 'Rwanda', 'Burundi', 'Sudan', 'South Sudan',
        'Somalia', 'Djibouti', 'Eritrea', 'Egypt', 'Libya', 'Tunisia', 'Algeria', 'Morocco',
        'Nigeria', 'Ghana', 'Senegal', 'Mali', 'Burkina Faso', 'Niger', 'Chad', 'Cameroon',
        'Central African Republic', 'Democratic Republic of the Congo', 'Republic of the Congo',
        'Gabon', 'Equatorial Guinea', 'Angola', 'Zambia', 'Zimbabwe', 'Mozambique', 'Malawi',
        'Botswana', 'Namibia', 'South Africa', 'Lesotho', 'Swaziland', 'Madagascar', 'Mauritius',
        'Seychelles', 'Comoros', 'Cape Verde', 'Sao Tome and Principe', 'Guinea-Bissau', 'Guinea',
        'Sierra Leone', 'Liberia', 'Ivory Coast', 'Togo', 'Benin'
    ]  # Note: This is a partial list; in practice, use a complete one

    neighboring_countries = ['Djibouti', 'Eritrea', 'Kenya', 'Somalia', 'South Sudan', 'Sudan']

    # Filter data
    ethiopia_df = df[df['Country Name'] == 'Ethiopia']
    global_df = df
    africa_df = df[df['Country Name'].isin(african_countries)]
    neighbors_df = df[df['Country Name'].isin(neighboring_countries)]


# Compute average death rates over time (all ages, both sexes)
    ethiopia_trend = ethiopia_df.groupby('Year')['Death Rate Per 100,000'].mean()
    global_trend = global_df.groupby('Year')['Death Rate Per 100,000'].mean()
    africa_trend = africa_df.groupby('Year')['Death Rate Per 100,000'].mean()
    neighbors_trend = neighbors_df.groupby('Year')['Death Rate Per 100,000'].mean()

    # Key stats for 1970 and 2010
    ethiopia_1970 = ethiopia_trend.loc[1970] if 1970 in ethiopia_trend.index else None
    ethiopia_2010 = ethiopia_trend.loc[2010] if 2010 in ethiopia_trend.index else None
    global_1970 = global_trend.loc[1970]
    global_2010 = global_trend.loc[2010]
    africa_1970 = africa_trend.loc[1970]
    africa_2010 = africa_trend.loc[2010]
    neighbors_1970 = neighbors_trend.loc[1970] if not neighbors_trend.empty else None
    neighbors_2010 = neighbors_trend.loc[2010] if not neighbors_trend.empty else None

    # Narrative
    ethiopia_decline = f"{(ethiopia_1970 - ethiopia_2010)/ethiopia_1970*100:.1f}%" if ethiopia_1970 and ethiopia_1970 > 0 else "N/A"
    global_decline = f"{(global_1970 - global_2010)/global_1970*100:.1f}%" if global_1970 > 0 else "N/A"
    africa_decline = f"{(africa_1970 - africa_2010)/africa_1970*100:.1f}%" if africa_1970 > 0 else "N/A"

    ethiopia_1970_str = f"{ethiopia_1970:.1f}" if ethiopia_1970 else "N/A"
    ethiopia_2010_str = f"{ethiopia_2010:.1f}" if ethiopia_2010 else "N/A"
    neighbors_1970_str = f"{neighbors_1970:.1f}" if neighbors_1970 else "N/A"
    neighbors_2010_str = f"{neighbors_2010:.1f}" if neighbors_2010 else "N/A"
    global_1970_str = f"{global_1970:.1f}"
    global_2010_str = f"{global_2010:.1f}"
    africa_1970_str = f"{africa_1970:.1f}"
    africa_2010_str = f"{africa_2010:.1f}"

    st.markdown("### Ethiopia Data Analysis")
    st.markdown(f"Ethiopia's mortality rate in 1970: {ethiopia_1970_str} per 100,000")
    st.markdown(f"Ethiopia's mortality rate in 2010: {ethiopia_2010_str} per 100,000")
    st.markdown(f"Global average in 1970: {global_1970_str}")
    st.markdown(f"African average in 1970: {africa_1970_str}")
    st.markdown(f"Ethiopia's decline: {ethiopia_decline}")
    st.markdown("Ethiopia's mortality trends show significant progress despite challenges.")

# ======================================================
# DASHBOARD PAGE
# ======================================================
elif menu == "Dashboard":

    st.title("📊 Interactive Mortality Analytics")

# --------------------------------------------------
    # FILTER CONTROLS
    # --------------------------------------------------
    st.sidebar.subheader("🔍 Filters")

    year = st.sidebar.selectbox(
        "Select Year",
        sorted(df["Year"].unique()),
        index=len(sorted(df["Year"].unique())) - 1  # Default to last year (2010)
    )

    country = st.sidebar.selectbox(
        "Select Country",
        ["All"] + sorted(df["Country Name"].unique())
    )

    sex = st.sidebar.selectbox(
        "Select Sex",
        ["All"] + sorted(df["Sex"].unique())
    )

    age_group = st.sidebar.selectbox(
        "Select Age Group",
        ["All"] + sorted(df["Age Group"].unique())
    )

    # Additional visualization controls
    metric = st.sidebar.selectbox(
        "Metric for charts",
        ["Number of Deaths", "Death Rate Per 100,000"]
    )

    year_min, year_max = st.sidebar.select_slider(
        "Year range",
        options=sorted(df["Year"].unique()),
        value=(int(df["Year"].min()), int(df["Year"].max()))
    )

    top_n = st.sidebar.number_input("Top N countries (bar)", min_value=3, max_value=50, value=10)

    # --------------------------------------------------
    # APPLY FILTERS
    # --------------------------------------------------
    df_filt = df[(df["Year"] >= year_min) & (df["Year"] <= year_max)]

    if country != "All":
        st.write(f"Applying country filter: '{country}'")
        st.write(f"Does '{country}' exist in df['Country Name']? {country in df['Country Name'].values}")
        df_filt = df_filt[df_filt["Country Name"] == country]
        st.write(f"After country filter, df_filt shape: {df_filt.shape}")
        if df_filt.empty:
            st.write("df_filt is empty after country filter. Check for exact string match, case sensitivity, or data availability in the year range.")

    if sex != "All":
        df_filt = df_filt[df_filt["Sex"] == sex]

    if age_group != "All":
        df_filt = df_filt[df_filt["Age Group"] == age_group]

    # Snapshot for KPIs and map (single year from slider)
    df_snapshot = df_filt[df_filt["Year"] == year]
    if df_snapshot.empty:
        st.warning(f"Selected year ({year}) is outside the year range ({year_min}–{year_max}). Using the latest year in range for KPIs and map.")
        df_snapshot = df_filt[df_filt["Year"] == df_filt["Year"].max()]

    # Debug: Show filtered data info
    st.write(f"Filtered df_filt shape: {df_filt.shape}")
    st.write("Sample rows from df_filt:")
    st.write(df_filt.head())
    st.write(f"Snapshot df_snapshot shape: {df_snapshot.shape}")
    st.write("Sample rows from df_snapshot:")
    st.write(df_snapshot.head())

    # --------------------------------------------------
    # KPI CALCULATIONS
    # --------------------------------------------------
    total_deaths = int(df_snapshot["Number of Deaths"].sum())
    avg_rate = df_snapshot["Death Rate Per 100,000"].mean()

    col1, col2 = st.columns(2)
    col1.metric("🧮 Total Deaths", f"{total_deaths:,}")
    col2.metric("📈 Avg Death Rate / 100k", f"{avg_rate:.2f}")

    # --------------------------------------------------
    # KPI SUMMARY TABLE
    # --------------------------------------------------
    kpi_df = pd.DataFrame({
        "Metric": [
            "Year", "Country",
            "Sex", "Age Group",
            "Total Deaths", "Average Death Rate"
        ],
        "Value": [
            year, country,
            sex, age_group,
            total_deaths, round(avg_rate, 2)
        ]
    })

    # --------------------------------------------------
    # DOWNLOADS
    # --------------------------------------------------
    st.sidebar.subheader("⬇️ Downloads")

    st.sidebar.download_button(
        "📥 Download Filtered Data (CSV)",
        df_filt.to_csv(index=False).encode("utf-8"),
        f"mortality_filtered_{year}.csv",
        "text/csv"
    )

    st.sidebar.download_button(
        "📊 Download KPI Summary (CSV)",
        kpi_df.to_csv(index=False).encode("utf-8"),
        "kpi_summary.csv",
        "text/csv"
    )

# --------------------------------------------------
    # KPI PDF GENERATION
    # --------------------------------------------------
    def generate_pdf(kpi_table):
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph("KPI Summary Report", styles["Title"]))
        elements.append(Spacer(1, 12))

        for _, row in kpi_table.iterrows():
            elements.append(
                Paragraph(f"<b>{row['Metric']}:</b> {row['Value']}", styles["Normal"])
            )
            elements.append(Spacer(1, 8))

        doc.build(elements)
        buffer.seek(0)
        return buffer

    pdf_buffer = generate_pdf(kpi_df)

    st.sidebar.download_button(
        "📄 Download KPI Report (PDF)",
        pdf_buffer,
        "kpi_summary_report.pdf",
        "application/pdf"
    )

    # ==================================================
    # 🌍 MAP VISUALIZATION (WORLD CHOROPLETH)
    # ==================================================
    st.subheader("🌍 Global Mortality Map")

    # Country center coordinates for focusing the map
    country_centers = {
        "Afghanistan": {"lat": 33.9391, "lon": 67.7100},
        "Albania": {"lat": 41.1533, "lon": 20.1683},
        "Algeria": {"lat": 28.0339, "lon": 1.6596},
        "Argentina": {"lat": -38.4161, "lon": -63.6167},
        "Australia": {"lat": -25.2744, "lon": 133.7751},
        "Brazil": {"lat": -14.2350, "lon": -51.9253},
        "Canada": {"lat": 56.1304, "lon": -106.3468},
        "China": {"lat": 35.8617, "lon": 104.1954},
        "Egypt": {"lat": 26.0963, "lon": 29.9538},
        "France": {"lat": 46.2276, "lon": 2.2137},
        "Germany": {"lat": 51.1657, "lon": 10.4515},
        "India": {"lat": 20.5937, "lon": 78.9629},
        "Indonesia": {"lat": -0.7893, "lon": 113.9213},
        "Iran": {"lat": 32.4279, "lon": 53.6880},
        "Iraq": {"lat": 33.2232, "lon": 43.6793},
        "Italy": {"lat": 41.8719, "lon": 12.5674},
        "Japan": {"lat": 36.2048, "lon": 138.2529},
        "Mexico": {"lat": 23.6345, "lon": -102.5528},
        "Nigeria": {"lat": 9.0820, "lon": 8.6753},
        "Pakistan": {"lat": 30.3753, "lon": 69.3451},
        "Russia": {"lat": 61.5240, "lon": 105.3188},
        "Saudi Arabia": {"lat": 23.8859, "lon": 45.0792},
        "South Africa": {"lat": -30.5595, "lon": 22.9375},
        "South Korea": {"lat": 35.9078, "lon": 127.7669},
        "Spain": {"lat": 40.4637, "lon": -3.7492},
        "Turkey": {"lat": 38.9637, "lon": 35.2433},
        "United Kingdom": {"lat": 55.3781, "lon": -3.4360},
        "United States": {"lat": 37.0902, "lon": -95.7129},
        "Vietnam": {"lat": 14.0583, "lon": 108.2772},
    }

    # Map shows countries for the year, filtered by all selections
    df_map = df[df["Year"] == year]
    if country != "All":
        df_map = df_map[df_map["Country Name"] == country]
    if sex != "All":
        df_map = df_map[df_map["Sex"] == sex]
    if age_group != "All":
        df_map = df_map[df_map["Age Group"] == age_group]

    map_df = (
        df_map
        .groupby(["Country Code", "Country Name"])
        .agg({"Number of Deaths": "sum"})
        .reset_index()
    )

    if map_df.empty:
        st.warning("No data for the selected filters.")
    else:
        # Set map projection based on selection
        if country != "All" and country in country_centers:
            center = country_centers[country]
            projection_type = "natural earth"
            projection_scale = 3  # Zoom in for single country
            title = f"Mortality in {country} ({year})"
        else:
            center = None
            projection_type = "natural earth"
            projection_scale = 1
            title = "Global Distribution of Mortality (filtered)"

        fig_map = px.choropleth(
            map_df,
            locations="Country Code",
            color="Number of Deaths",
            hover_name="Country Name",
            color_continuous_scale="Reds",
            title=title
        )

        # Update geo settings for projection and center
        fig_map.update_geos(
            projection_type=projection_type,
            center=center,
            projection_scale=projection_scale
        )

        st.plotly_chart(fig_map)

    # ==================================================
    # TREND ANALYSIS
    # ==================================================
    st.subheader("📉 Mortality Trend Over Time")

    trend_df = df[(df["Year"] >= year_min) & (df["Year"] <= year_max)].copy()
    if country != "All":
        trend_df = trend_df[trend_df["Country Name"] == country]
    if sex != "All":
        trend_df = trend_df[trend_df["Sex"] == sex]
    if age_group != "All":
        trend_df = trend_df[trend_df["Age Group"] == age_group]

    # choose y axis metric
    y_col = metric

    # If country is "All", aggregate data by year
    if country == "All":
        if y_col == "Number of Deaths":
            trend_df = trend_df.groupby("Year")[y_col].sum().reset_index()
        else:  # Death Rate Per 100,000
            trend_df = trend_df.groupby("Year")[y_col].mean().reset_index()

    if trend_df.empty:
        st.warning("No data available for the selected filters and year range.")
    else:
        fig_line = px.line(
            trend_df,
            x="Year",
            y=y_col,
            title=f"{y_col} Trends ({year_min}–{year_max})",
            markers=True
        )
        fig_line.update_xaxes(rangeslider_visible=True)
        st.plotly_chart(fig_line)
    

    # Top N countries bar (snapshot by selected year, global view)
    df_top = df[df["Year"] == year]
    if sex != "All":
        df_top = df_top[df_top["Sex"] == sex]
    if age_group != "All":
        df_top = df_top[df_top["Age Group"] == age_group]

    st.subheader(f"Top {top_n} Countries by {metric} (snapshot)")
    if df_top.empty:
        st.warning("No data for the selected year and filters.")
    else:
        # choose aggregation: sum for counts, mean for rates
        if metric == "Number of Deaths":
            agg = df_top.groupby("Country Name")[metric].sum().reset_index()
        else:
            agg = df_top.groupby("Country Name")[metric].mean().reset_index()

        top_df = agg.nlargest(top_n, metric)
        fig_top = px.bar(top_df.sort_values(metric), x=metric, y="Country Name", orientation="h", title=f"Top {top_n} Countries by {metric}")
        st.plotly_chart(fig_top)

# ==================================================
    # AGE GROUP ANALYSIS
    # ==================================================
    st.subheader("📊 Deaths by Age Group")

    if age_group == "All":
        # stacked by sex for comparison
        age_df = (
            df_filt.groupby(["Age Group", "Sex"])["Number of Deaths"]
            .sum()
            .reset_index()
        )
        fig_age = px.bar(
            age_df,
            x="Age Group",
            y="Number of Deaths",
            color="Sex",
            barmode="stack",
            title="Total Deaths by Age Group (stacked by Sex)"
        )
    else:
        age_df = (
            df_filt.groupby("Age Group")["Number of Deaths"]
            .sum()
            .reset_index()
        )
        fig_age = px.bar(
            age_df,
            x="Age Group",
            y="Number of Deaths",
            title="Total Deaths by Age Group"
        )

    st.plotly_chart(fig_age)

# ======================================================
# HELP PAGE
# ======================================================
elif menu == "Help":
    st.title("❓ Help & Documentation")

    st.markdown("### 🆘 Quick Help Buttons")
    st.markdown("Click any button below to get immediate help:")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button("📋 How to Use"):
            st.session_state.help_section = "usage"

    with col2:
        if st.button("🔧 Troubleshooting"):
            st.session_state.help_section = "troubleshooting"

    with col3:
        if st.button("📞 Contact"):
            st.session_state.help_section = "contact"

    with col4:
        if st.button("❓ FAQ"):
            st.session_state.help_section = "faq"

    # Display content based on selected section
    if 'help_section' in st.session_state:
        if st.session_state.help_section == "usage":
            st.markdown("---")
            st.subheader("📋 How to Use the Dashboard")

            with st.expander("🎯 Getting Started", expanded=True):
                st.markdown("""
                1. **Navigation**: Use the sidebar menu to switch between Home, Dashboard, and Help pages.
                2. **Dashboard Access**: Click 'Dashboard' to explore the interactive visualizations.
                3. **Filters**: Use the sidebar controls to customize what data you see.
                """)

            with st.expander("🔍 Using Filters"):
                st.markdown("""
                - **Year**: Select from available years (1970, 1980, 1990, 2000, 2010)
                - **Country**: Choose 'All' for global view or select a specific country
                - **Sex**: Filter by Male, Female, or Both
                - **Age Group**: Select specific age ranges or 'All'
                - **Year Range**: For trend analysis, select start and end years
                """)

            with st.expander("📊 Understanding Visualizations"):
                st.markdown("""
                - **Map**: Shows mortality data geographically. Click countries for details.
                - **Line Chart**: Displays trends over time. Clean single lines for selected filters.
                - **KPIs**: Key metrics showing total deaths and average rates.
                """)

            with st.expander("⬇️ Downloads"):
                st.markdown("""
                - **Filtered Data**: Download CSV of your current data selection
                - **KPI Summary**: Export key metrics as CSV
                - **PDF Report**: Generate comprehensive PDF with KPIs and analysis
                """)

        elif st.session_state.help_section == "troubleshooting":
            st.markdown("---")
            st.subheader("🔧 Troubleshooting Guide")

            with st.expander("❌ 'No data for selected filters' message", expanded=True):
                st.markdown("""
                **Cause**: Selected year has no data (data only available for 1970, 1980, 1990, 2000, 2010)

                **Solution**: Choose one of the available years from the dropdown.
                """)

            with st.expander("🐌 Dashboard is slow or unresponsive"):
                st.markdown("""
                **Solutions**:
                - Reduce the year range in filters
                - Select a specific country instead of 'All'
                - Close other browser tabs
                - Try refreshing the page
                """)

            with st.expander("📊 Charts not loading"):
                st.markdown("""
                **Check**:
                - Internet connection is stable
                - Browser allows JavaScript
                - Try clearing browser cache
                - Refresh the page
                """)

            with st.expander("⬇️ Download not working"):
                st.markdown("""
                **Solutions**:
                - Check browser download settings
                - Ensure pop-ups are allowed
                - Try a different browser
                - Contact support if issue persists
                """)

            with st.expander("🌍 Map not showing data"):
                st.markdown("""
                **Check**:
                - Year is selected from available options
                - Country selection is valid
                - Try zooming out or refreshing
                """)

        elif st.session_state.help_section == "contact":
            st.markdown("---")
            st.subheader("📞 Contact Information")

            st.markdown("""
            ### 👨‍💻 Developer Support
            **Email**: rekikyosef44@gmail.com
            **Response Time**: Within 24 hours

            ### 📧 General Inquiries
            **Email**: redietgoshu06@gmail.com
            """)

            st.markdown("---")
            st.markdown("### 💬 Send us a Message")
            contact_form = st.form("contact_form")
            with contact_form:
                name = st.text_input("Your Name")
                email = st.text_input("Your Email")
                issue_type = st.selectbox("Issue Type", ["Bug Report", "Feature Request", "General Question", "Other"])
                message = st.text_area("Message", height=100)
                submitted = st.form_submit_button("Send Message")

                if submitted:
                    st.success("✅ Message sent successfully! We'll get back to you soon.")

        elif st.session_state.help_section == "faq":
            st.markdown("---")
            st.subheader("❓ Frequently Asked Questions")

            with st.expander("What years does the data cover?", expanded=True):
                st.markdown("""
                The dataset includes mortality data for: **1970, 1980, 1990, 2000, and 2010**.

                This represents comprehensive global health estimates from the IHME GBD study, not annual data.
                """)

            with st.expander("Why can't I select individual years between 1970-2010?"):
                st.markdown("""
                The data is collected at 10-year intervals as part of the Global Burden of Disease methodology.

                This allows for more accurate modeling and cross-validation of mortality estimates.
                """)

            with st.expander("What do the different age groups represent?"):
                st.markdown("""
                - **0-6 days**: Neonatal period
                - **7-27 days**: Early infancy
                - **28-364 days**: Later infancy
                - **1-4 years**: Early childhood
                - **5-9 years**: Middle childhood
                - **10-14, 15-19**: Adolescence
                - **20+**: Adult age groups
                """)

            with st.expander("How is the data sourced?"):
                st.markdown("""
                Data comes from the **Institute for Health Metrics and Evaluation (IHME)** Global Burden of Disease Study 2010.

                It combines vital registration, census data, surveys, and statistical modeling for comprehensive coverage.
                """)

            with st.expander("Can I use this data for research?"):
                st.markdown("""
                Yes, with proper attribution to IHME GBD 2010.

                Please cite: "Global Burden of Disease Study 2010, Institute for Health Metrics and Evaluation"
                """)

    # Clear button
    if st.button("🔄 Clear Help Selection"):
        if 'help_section' in st.session_state:
            del st.session_state.help_section
        st.rerun()