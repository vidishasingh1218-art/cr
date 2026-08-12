import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# 1. Page Configuration & Custom Theme Styling
st.set_page_config(
    page_title="Executive Churn & ROI Dashboard",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for executive aesthetic
st.markdown("""
<style>
    .main { background-color: #0e1117; }
    div[data-testid="stMetricValue"] { font-size: 28px; font-weight: bold; color: #00d4b1; }
    .stMetric { background-color: #1a1f2c; padding: 15px; border-radius: 10px; border-left: 5px solid #00d4b1; }
</style>
""", unsafe_allow_html=True)

# 2. Database Connection & Data Load
@st.cache_data
def load_data():
    conn = sqlite3.connect('bank_churn.db')
    cursor = conn.cursor()
    
    # Ensure SQL View Exists
    cursor.execute("DROP VIEW IF EXISTS v_customer_risk_features;")
    cursor.execute("""
    CREATE VIEW v_customer_risk_features AS
    SELECT 
        customer_id, surname, geography, gender, age, balance, num_of_products, is_active_member, exited,
        CASE WHEN age BETWEEN 46 AND 60 THEN 1 ELSE 0 END AS is_high_risk_age,
        CASE WHEN num_of_products = 1 OR num_of_products >= 3 THEN 1 ELSE 0 END AS is_product_friction,
        CASE WHEN geography = 'Germany' THEN 1 ELSE 0 END AS is_german_risk,
        CASE WHEN is_active_member = 0 THEN 1 ELSE 0 END AS is_inactive_risk,
        (
            (CASE WHEN age BETWEEN 46 AND 60 THEN 1 ELSE 0 END) +
            (CASE WHEN num_of_products = 1 OR num_of_products >= 3 THEN 1 ELSE 0 END) +
            (CASE WHEN geography = 'Germany' THEN 1 ELSE 0 END) +
            (CASE WHEN is_active_member = 0 THEN 1 ELSE 0 END)
        ) AS composite_risk_score
    FROM bank_customers;
    """)
    
    df = pd.read_sql_query("SELECT * FROM v_customer_risk_features", conn)
    conn.close()
    
    # Create Age Bracket Column
    df['age_group'] = pd.cut(df['age'], bins=[0, 30, 45, 60, 100], labels=['<30 (Young)', '30-45 (Mid)', '46-60 (Mature)', '>60 (Senior)'])
    return df

df = load_data()

# 3. Sidebar Filtering Controls
st.sidebar.image("https://img.icons8.com/isometric-headers/100/bank.png", width=60)
st.sidebar.title("Executive Control Panel")
st.sidebar.markdown("---")

countries = st.sidebar.multiselect("Geography", df['geography'].unique(), default=df['geography'].unique())
genders = st.sidebar.multiselect("Gender", df['gender'].unique(), default=df['gender'].unique())
activity = st.sidebar.radio("Member Status", ["All", "Active Only", "Inactive Only"])

# Filter Dataset
df_filtered = df[(df['geography'].isin(countries)) & (df['gender'].isin(genders))]
if activity == "Active Only":
    df_filtered = df_filtered[df_filtered['is_active_member'] == 1]
elif activity == "Inactive Only":
    df_filtered = df_filtered[df_filtered['is_active_member'] == 0]

# 4. Top KPI Cards Banner
st.title("🏦 Bank Churn & Capital Risk Analytics")
st.markdown("##### Real-time Risk Monitoring & Capital Preservation Suite")

col1, col2, col3, col4 = st.columns(4)
total_users = len(df_filtered)
avg_churn = df_filtered['exited'].mean() * 100
high_risk_loss = df_filtered[(df_filtered['composite_risk_score'] >= 3) & (df_filtered['exited'] == 1)]['balance'].sum()
pres_25 = high_risk_loss * 0.25

col1.metric("Selected Accounts", f"{total_users:,}")
col2.metric("Baseline Churn Rate", f"{avg_churn:.2f}%")
col3.metric("Leaked Capital (High Risk)", f"${high_risk_loss/1e6:.2f}M")
col4.metric("Preserved Capital (25% Saved)", f"${pres_25/1e6:.2f}M")

st.markdown("---")

# 5. Dashboard Tab Architecture
tab1, tab2, tab3 = st.tabs(["📊 Operational Risk Drivers", "🎯 Predictive Risk Scoring", "💰 Retention ROI Modeling"])

# --- TAB 1: OPERATIONAL DRIVERS ---
with tab1:
    st.subheader("Operational & Demographic Bottlenecks")
    c1, c2 = st.columns(2)
    
    # Product Friction Visual
    df_prod = df_filtered.groupby('num_of_products')['exited'].mean().reset_index()
    df_prod['churn_pct'] = df_prod['exited'] * 100
    fig_prod = px.bar(
        df_prod, x='num_of_products', y='churn_pct',
        title="<b>Product Portfolio Friction (2-Product Sweet Spot)</b>",
        labels={'num_of_products': 'Products Held', 'churn_pct': 'Churn Rate (%)'},
        color='churn_pct', color_continuous_scale='Reds', text_auto='.1f'
    )
    fig_prod.update_layout(template="plotly_dark", height=400)
    c1.plotly_chart(fig_prod, use_container_width=True)
    
    # Age Cohort Visual
    df_age = df_filtered.groupby('age_group')['exited'].mean().reset_index()
    df_age['churn_pct'] = df_age['exited'] * 100
    fig_age = px.bar(
        df_age, x='age_group', y='churn_pct',
        title="<b>Life-Stage Risk Cohort (46-60 Mature Spike)</b>",
        labels={'age_group': 'Age Bracket', 'churn_pct': 'Churn Rate (%)'},
        color='churn_pct', color_continuous_scale='Blues', text_auto='.1f'
    )
    fig_age.update_layout(template="plotly_dark", height=400)
    c2.plotly_chart(fig_age, use_container_width=True)

# --- TAB 2: PREDICTIVE RISK SCORE ---
with tab2:
    st.subheader("SQL Engineered Composite Risk Score (0 - 4)")
    c3, c4 = st.columns([2, 1])
    
    # Risk Score Bar Chart
    df_risk = df_filtered.groupby('composite_risk_score')['exited'].mean().reset_index()
    df_risk['churn_pct'] = df_risk['exited'] * 100
    fig_risk = px.bar(
        df_risk, x='composite_risk_score', y='churn_pct',
        title="<b>Churn Scaling Across Composite Risk Scores</b>",
        labels={'composite_risk_score': 'Risk Score (0=Low, 4=Critical)', 'churn_pct': 'Churn Rate (%)'},
        color='churn_pct', color_continuous_scale='Oranges', text_auto='.1f'
    )
    fig_risk.update_layout(template="plotly_dark", height=420)
    c3.plotly_chart(fig_risk, use_container_width=True)
    
    # Risk Score Customer Breakdown Table
    st.markdown("#### High-Risk Customer Distribution")
    risk_summary = df_filtered.groupby('composite_risk_score').agg(
        Total_Accounts=('customer_id', 'count'),
        Churn_Rate=('exited', lambda x: f"{x.mean()*100:.2f}%"),
        Avg_Balance=('balance', lambda x: f"${x.mean():,.2f}")
    ).reset_index()
    c4.dataframe(risk_summary, height=350, use_container_width=True)

# --- TAB 3: FINANCIAL ROI MODELING ---
with tab3:
    st.subheader("Capital Retention Campaign ROI Matrix")
    
    roi_scenarios = pd.DataFrame({
        'Retention Scenario': ['10% Saved', '25% Saved', '50% Saved'],
        'Preserved Capital ($M)': [high_risk_loss * 0.10 / 1e6, high_risk_loss * 0.25 / 1e6, high_risk_loss * 0.50 / 1e6]
    })
    
    fig_roi = px.bar(
        roi_scenarios, x='Retention Scenario', y='Preserved Capital ($M)',
        title="<b>Preserved Deposit Capital by Retention Campaign Scenario</b>",
        color='Preserved Capital ($M)', color_continuous_scale='Viridis', text_auto='.2f'
    )
    fig_roi.update_layout(template="plotly_dark", height=420)
    st.plotly_chart(fig_roi, use_container_width=True)