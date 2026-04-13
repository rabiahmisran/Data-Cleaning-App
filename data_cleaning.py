import io
from typing import Optional, Tuple

import pandas as pd
import streamlit as st


st.set_page_config(page_title="Data Cleaning App", page_icon="🧹", layout="wide")


# -----------------------------
# Helper functions
# -----------------------------

def load_file(uploaded_file) -> Tuple[Optional[pd.DataFrame], Optional[str], Optional[str]]:
    """
    Load CSV or Excel file into a DataFrame.
    Returns: (dataframe, extension, error_message)
    """
    if uploaded_file is None:
        return None, None, None

    file_name = uploaded_file.name.lower()

    try:
        if file_name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
            return df, "csv", None
        if file_name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(uploaded_file)
            return df, "excel", None
        return None, None, "Unsupported file type. Please upload a CSV or Excel file."
    except Exception as exc:
        return None, None, f"Error reading file: {exc}"



def missing_value_summary(df: pd.DataFrame) -> pd.DataFrame:
    summary = pd.DataFrame({
        "column": df.columns,
        "missing_count": df.isna().sum().values,
        "missing_percent": (df.isna().sum().values / len(df) * 100).round(2) if len(df) > 0 else 0,
    })
    return summary.sort_values(by="missing_count", ascending=False)



def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")



def to_excel_bytes(df: pd.DataFrame) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Cleaned_Data")
    output.seek(0)
    return output.read()


# -----------------------------
# App UI
# -----------------------------

st.title("🧹 Data Cleaning App")
st.write(
    "Upload a CSV or Excel file, inspect missing values and duplicates, clean the data, and download the cleaned file."
)

uploaded_file = st.file_uploader("Upload your file", type=["csv", "xlsx", "xls"])

df, file_type, error_message = load_file(uploaded_file)

if error_message:
    st.error(error_message)

if df is not None:
    if "working_df" not in st.session_state or st.session_state.get("current_file_name") != uploaded_file.name:
        st.session_state.working_df = df.copy()
        st.session_state.original_df = df.copy()
        st.session_state.current_file_name = uploaded_file.name

    working_df = st.session_state.working_df

    st.subheader("Dataset Preview")
    st.dataframe(working_df.head(20), use_container_width=True)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Rows", working_df.shape[0])
    col2.metric("Columns", working_df.shape[1])
    col3.metric("Missing Values", int(working_df.isna().sum().sum()))
    col4.metric("Duplicate Rows", int(working_df.duplicated().sum()))

    st.divider()

    # Missing values section
    st.subheader("Missing Values Analysis")
    mv_summary = missing_value_summary(working_df)
    st.dataframe(mv_summary, use_container_width=True)

    with st.expander("Handle Missing Values"):
        st.write("Choose how you want to handle missing values.")

        strategy = st.selectbox(
            "Select a missing value handling method",
            [
                "Fill numeric columns with mean and text columns with mode",
                "Fill all missing values with 0 / 'Unknown'",
                "Fill forward (ffill)",
                "Fill backward (bfill)",
            ],
        )

        if st.button("Handle Missing Values", use_container_width=True):
            cleaned_df = working_df.copy()

            if strategy == "Fill numeric columns with mean and text columns with mode":
                for col in cleaned_df.columns:
                    if cleaned_df[col].isna().any():
                        if pd.api.types.is_numeric_dtype(cleaned_df[col]):
                            cleaned_df[col] = cleaned_df[col].fillna(cleaned_df[col].mean())
                        else:
                            mode_series = cleaned_df[col].mode(dropna=True)
                            fill_value = mode_series.iloc[0] if not mode_series.empty else "Unknown"
                            cleaned_df[col] = cleaned_df[col].fillna(fill_value)

            elif strategy == "Fill all missing values with 0 / 'Unknown'":
                for col in cleaned_df.columns:
                    if pd.api.types.is_numeric_dtype(cleaned_df[col]):
                        cleaned_df[col] = cleaned_df[col].fillna(0)
                    else:
                        cleaned_df[col] = cleaned_df[col].fillna("Unknown")

            elif strategy == "Fill forward (ffill)":
                cleaned_df = cleaned_df.ffill()

            elif strategy == "Fill backward (bfill)":
                cleaned_df = cleaned_df.bfill()

            st.session_state.working_df = cleaned_df
            st.success("Missing values handled successfully.")
            st.rerun()

    if st.button("Remove Missing Values", use_container_width=True):
        before_rows = working_df.shape[0]
        st.session_state.working_df = working_df.dropna()
        after_rows = st.session_state.working_df.shape[0]
        st.success(f"Rows with missing values removed. {before_rows - after_rows} row(s) deleted.")
        st.rerun()

    st.divider()

    # Duplicate values section
    st.subheader("Duplicate Records Analysis")
    duplicate_count = int(working_df.duplicated().sum())
    st.write(f"Number of duplicate rows: **{duplicate_count}**")

    if duplicate_count > 0:
        st.dataframe(working_df[working_df.duplicated()].head(20), use_container_width=True)

    if st.button("Remove Duplicate Values", use_container_width=True):
        before_rows = working_df.shape[0]
        st.session_state.working_df = working_df.drop_duplicates()
        after_rows = st.session_state.working_df.shape[0]
        st.success(f"Duplicate rows removed. {before_rows - after_rows} row(s) deleted.")
        st.rerun()

    st.divider()

    # Reset and download section
    st.subheader("Download Cleaned File")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Reset to Original Data", use_container_width=True):
            st.session_state.working_df = st.session_state.original_df.copy()
            st.success("Data reset to original uploaded file.")
            st.rerun()

    cleaned_df = st.session_state.working_df

    base_name = uploaded_file.name.rsplit(".", 1)[0]

    with col_b:
        if file_type == "csv":
            st.download_button(
                label="Download Cleaned CSV",
                data=to_csv_bytes(cleaned_df),
                file_name=f"{base_name}_cleaned.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.download_button(
                label="Download Cleaned Excel",
                data=to_excel_bytes(cleaned_df),
                file_name=f"{base_name}_cleaned.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

    st.subheader("Cleaned Data Preview")
    st.dataframe(cleaned_df.head(20), use_container_width=True)

else:
    st.info("Please upload a CSV or Excel file to begin.")
