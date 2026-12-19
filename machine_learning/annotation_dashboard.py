from pathlib import Path

import pandas as pd
import streamlit as st

from annotate_rss_assisted import load_model, CATEGORIES

DATA = Path(
    "machine_learning/datasets/processed/rss_v3_review.csv"
)

LABELS = list(CATEGORIES.values())

st.set_page_config(
    page_title="TechWatch AI - Data Annotation",
    page_icon="🧠",
    layout="wide",
)

@st.cache_resource
def get_model():
    return load_model()


def load_data():
    return pd.read_csv(
        DATA,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )


def save_annotation(article_id, reviewer, role, category=None):

    df = load_data()

    mask = df["id"].eq(article_id)

    if mask.sum() != 1:
        raise ValueError("Invalid article ID.")

    index = df.index[mask][0]

    if df.at[index, "dataset_role"] != role:
        raise ValueError("Invalid dataset role.")

    if df.at[index, "review_status"] == "validated":
        raise ValueError("Article already validated.")

    if category is None:

        df.at[index, "review_status"] = "deferred"

    else:

        if category not in LABELS:
            raise ValueError("Invalid category.")

        df.at[index, "category"] = category
        df.at[index, "review_status"] = "validated"
        df.at[index, "reviewer"] = reviewer

        df.at[index, "label_origin"] = (
            "human_assisted"
            if role == "development"
            else "human_manual"
        )

    temporary = DATA.with_suffix(".dashboard.tmp")

    df.to_csv(
        temporary,
        index=False,
        encoding="utf-8-sig",
    )

    temporary.replace(DATA)


if not DATA.exists():

    st.error("RSS V3 dataset not found.")
    st.stop()


df = load_data()

st.title("TechWatch AI - Annotation Dashboard")

st.caption(
    "Human validation of technological articles for ML V3"
)

with st.sidebar:

    st.header("Configuration")

    reviewer = st.selectbox(
        "Annotator",
        ["Yassine", "Aymen"],
    )

    role = st.radio(
        "Dataset",
        ["development", "test"],
        format_func=lambda value: {
            "development": "Development - ML assisted",
            "test": "Independent test - Blind annotation",
        }[value],
    )

    review_deferred = st.checkbox(
        "Review deferred articles",
        value=False,
    )

    st.divider()

    st.info(
        "Use only one annotation session at a time."
    )


validated = df[
    df["review_status"] == "validated"
]

pending_count = (
    df["review_status"].eq("pending").sum()
)

deferred_count = (
    df["review_status"].eq("deferred").sum()
)

columns = st.columns(4)

columns[0].metric("Total articles", len(df))
columns[1].metric("Validated", len(validated))
columns[2].metric("Pending", int(pending_count))
columns[3].metric("Deferred", int(deferred_count))

progress = len(validated) / len(df)

st.progress(
    progress,
    text=f"Overall progress: {progress:.2%}",
)

st.divider()

left, right = st.columns([3, 2])

role_df = df[df["dataset_role"] == role]

status = "deferred" if review_deferred else "pending"

pending = role_df[
    role_df["review_status"] == status
]


with left:

    st.subheader("Article review")

    if pending.empty:

        st.success("No articles remaining in this queue.")

    else:

        article = pending.iloc[0]

        article_id = article["id"]

        st.caption(f"Article ID: {article_id}")

        st.markdown("### " + article["title"])

        st.caption(
            f"Source: {article['source']}"
        )

        st.write(
            article["content"]
            or "No description available."
        )

        if role == "development":

            model = get_model()

            text = (
                article["title"]
                + "\n"
                + article["content"]
            )

            probabilities = model.predict_proba([text])[0]

            best_index = probabilities.argmax()

            suggestion = str(
                model.classes_[best_index]
            )

            probability = float(
                probabilities[best_index]
            )

            st.info(
                f"ML suggestion: {suggestion} "
                f"({probability:.2%})"
            )

            st.caption(
                "Verify the suggestion before selecting a category."
            )

        else:

            st.warning(
                "Blind annotation: model predictions are hidden."
            )

        category = st.radio(
            "Select the correct category",
            LABELS,
            index=None,
            key=f"category_{article_id}",
        )

        save_col, defer_col = st.columns(2)

        if save_col.button(
            "Validate annotation",
            type="primary",
            disabled=category is None,
            width="stretch",
        ):

            try:

                save_annotation(
                    article_id,
                    reviewer,
                    role,
                    category,
                )

                st.rerun()

            except (ValueError, OSError) as error:

                st.error(str(error))

        if defer_col.button(
            "Defer article",
            disabled=review_deferred,
            width="stretch",
        ):

            try:

                save_annotation(
                    article_id,
                    reviewer,
                    role,
                )

                st.rerun()

            except (ValueError, OSError) as error:

                st.error(str(error))


with right:

    st.subheader("Annotation progress")

    for dataset_role in ["development", "test"]:

        subset = df[
            df["dataset_role"] == dataset_role
        ]

        total = len(subset)

        completed = int(
            subset["review_status"]
            .eq("validated")
            .sum()
        )

        st.write(
            f"{dataset_role.capitalize()}: "
            f"{completed}/{total}"
        )

        st.progress(
            completed / total if total else 0
        )

    st.divider()

    st.subheader("Validated categories")

    selected_validated = role_df[
        role_df["review_status"] == "validated"
    ]

    counts = (
        selected_validated["category"]
        .value_counts()
        .reindex(LABELS, fill_value=0)
    )

    st.bar_chart(counts)

    st.dataframe(
        counts.rename("Articles"),
        width="stretch",
    )

    st.subheader("Reviewers")

    st.dataframe(
        validated["reviewer"]
        .value_counts()
        .rename("Validated articles"),
        width="stretch",
    )
