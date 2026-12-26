import streamlit as st
import pandas as pd
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(
    page_title="Model Report Card",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Model Report Card")
st.caption("Evaluating Bundesliga match prediction performance")

# Load evaluation results
query = """
SELECT
    model_name,
    train_start_year,
    train_end_year,
    test_start_year,
    test_end_year,
    test_brier_score,
    baseline_brier_score,
    home_accuracy,
    draw_accuracy,
    away_accuracy,
    total_test_matches,
    evaluated_at
FROM model_evaluation
ORDER BY evaluated_at DESC
"""

try:
    df = pd.read_sql(text(query), engine)

    if df.empty:
        st.warning("No model evaluation results found. Run save_model_metrics.py first.")
        st.stop()

    latest = df.iloc[0]

    # Main metrics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Model Brier Score",
        f"{latest['test_brier_score']:.4f}"
    )

    col2.metric(
        "Baseline Brier Score",
        f"{latest['baseline_brier_score']:.4f}"
    )

    improvement = (
        (latest["baseline_brier_score"] - latest["test_brier_score"])
        / latest["baseline_brier_score"] * 100
        if latest["baseline_brier_score"] else 0
    )

    col3.metric(
        "Improvement vs Baseline",
        f"{improvement:.2f}%"
    )

    col4.metric(
        "Test Matches",
        f"{int(latest['total_test_matches']):,}"
    )

    st.divider()

    # Evaluation period
    st.subheader("Evaluation Details")

    st.write(f"**Model:** {latest['model_name']}")
    st.write(
        f"**Training period:** {int(latest['train_start_year'])}–"
        f"{int(latest['train_end_year'])}"
    )
    st.write(
        f"**Testing period:** {int(latest['test_start_year'])}–"
        f"{int(latest['test_end_year'])}"
    )

    st.divider()

    # Class-wise performance
    st.subheader("Class-wise Prediction Performance")

    performance = pd.DataFrame({
        "Outcome": ["Home Win", "Draw", "Away Win"],
        "Recall": [
            latest["home_accuracy"],
            latest["draw_accuracy"],
            latest["away_accuracy"]
        ]
    })

    performance["Recall"] = performance["Recall"].astype(float)

    col1, col2 = st.columns(2)

    with col1:
        st.bar_chart(
            performance.set_index("Outcome"),
            y="Recall"
        )

    with col2:
        for _, row in performance.iterrows():
            st.write(f"**{row['Outcome']}**")
            st.progress(
                max(0.0, min(1.0, float(row["Recall"])))
            )
            st.write(f"{row['Recall']:.2%}")

    st.divider()

    # Evaluation history
    st.subheader("Evaluation History")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "A lower Brier Score indicates better probabilistic predictions. "
        "Class-wise recall measures how often each actual outcome was correctly predicted."
    )

except Exception as e:
    st.error(f"Unable to load model evaluation data: {e}")