
from pathlib import Path
import joblib
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import matplotlib.pyplot as plt
from supabase import create_client

# PAGE CONFIGURATION
st.set_page_config(
    page_title="AI Customer Churn SaaS",
    page_icon="📊",
    layout="wide"
)

# PROFESSIONAL DESIGN
st.markdown("""
<style>
.stApp {
    background-color: #0E1117;
}
[data-testid="stSidebar"] {
    background-color: #161B22;
}
[data-testid="stMetric"] {
    background-color: #1C2533;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #303B4B;
}
h1, h2, h3 {
    color: #58A6FF;
}
.stButton button, .stDownloadButton button {
    border-radius: 8px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

# SUPABASE CONNECTION
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

# RESTORE SESSION
if st.session_state.get("recovery_verified"):
    access_token = st.session_state.get("recovery_access_token")
    refresh_token = st.session_state.get("recovery_refresh_token")
else:
    access_token = st.session_state.get("supabase_access_token")
    refresh_token = st.session_state.get("supabase_refresh_token")

if access_token and refresh_token:
    try:
        supabase.auth.set_session(access_token, refresh_token)
    except Exception:
        if st.session_state.get("recovery_verified"):
            st.session_state["recovery_verified"] = False
            st.session_state.pop("recovery_access_token", None)
            st.session_state.pop("recovery_refresh_token", None)
        else:
            st.session_state["logged_in"] = False
            st.session_state.pop("supabase_access_token", None)
            st.session_state.pop("supabase_refresh_token", None)

# PASSWORD RECOVERY LINK
def capture_recovery_tokens():
    components.html(
        """
        <script>
        const hash = window.parent.location.hash;

        if (hash && hash.includes("access_token=")) {
            const params = new URLSearchParams(hash.substring(1));
            const access = params.get("access_token");
            const refresh = params.get("refresh_token");
            const type = params.get("type");

            if (access && refresh && type === "recovery") {
                const url = new URL(window.parent.location.href);
                url.hash = "";
                url.searchParams.set("recovery_access_token", access);
                url.searchParams.set("recovery_refresh_token", refresh);
                url.searchParams.set("recovery_type", type);
                window.parent.location.replace(url.toString());
            }
        }
        </script>
        """,
        height=0
    )

capture_recovery_tokens()

# MODEL FILE PATHS
ROOT = Path(__file__).resolve().parent

def find_model_file(filename):
    for candidate in (
        ROOT / filename,
        ROOT / "models" / filename
    ):
        if candidate.exists():
            return candidate
    return None

MODEL_PATH = find_model_file("churn_model.pkl")
COLUMNS_PATH = find_model_file("model_columns.pkl")

# APP HEADER
st.title("📊 AI-Powered Customer Churn Prediction")
st.caption("Smart SaaS Platform | Customer Retention Analytics")
st.divider()

# LOGIN / REGISTER / RESET PASSWORD
if not st.session_state.get("logged_in", False):

    st.subheader("🏢 Company Portal")

    tab1, tab2, tab3 = st.tabs([
        "Login",
        "Register",
        "Reset Password"
    ])

    # LOGIN
    with tab1:
        st.subheader("Company Login")

        login_email = st.text_input(
            "Email",
            key="login_email"
        )

        login_password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login", use_container_width=True):
            if login_email.strip() and login_password:
                try:
                    response = supabase.auth.sign_in_with_password({
                        "email": login_email.strip(),
                        "password": login_password
                    })

                    if response.session is None:
                        st.error("Please verify your email first.")
                    else:
                        st.session_state["supabase_access_token"] = (
                            response.session.access_token
                        )
                        st.session_state["supabase_refresh_token"] = (
                            response.session.refresh_token
                        )
                        st.session_state["logged_in"] = True
                        st.session_state["user_id"] = response.user.id
                        st.session_state["user_metadata"] = (
                            response.user.user_metadata or {}
                        )
                        st.session_state["user_email"] = login_email.strip()

                        st.success("Login successful!")
                        st.rerun()

                except Exception as e:
                    st.error(f"Login failed: {e}")
            else:
                st.warning("Enter email and password.")

        if st.button("Forgot Password"):
            if login_email.strip():
                try:
                    supabase.auth.reset_password_for_email(
                        login_email.strip(),
                        options={
                            "redirect_to":
                            "https://churn-prediction-app-azns7bm2lq8q6h4l3jpzyu.streamlit.app/"
                        }
                    )
                    st.success("Password reset link sent. Check your email.")
                except Exception as e:
                    st.error(f"Password reset failed: {e}")
            else:
                st.warning("Enter your email first.")

    # REGISTER
    with tab2:
        st.subheader("New Company Registration")

        company_name = st.text_input("Company Name", key="reg_company")
        owner_name = st.text_input("Owner Name", key="reg_owner")
        company_email = st.text_input("Company Email", key="reg_email")

        company_password = st.text_input(
            "Create Password",
            type="password",
            key="reg_password"
        )

        company_address = st.text_area(
            "Company Address",
            key="reg_address"
        )

        if st.button("Register Company", use_container_width=True):
            if all([
                company_name.strip(),
                owner_name.strip(),
                company_email.strip(),
                company_password,
                company_address.strip()
            ]):
                if len(company_password) < 6:
                    st.error("Password must contain at least 6 characters.")
                else:
                    try:
                        supabase.auth.sign_up({
                            "email": company_email.strip(),
                            "password": company_password,
                            "options": {
                                "data": {
                                    "company_name": company_name.strip(),
                                    "owner_name": owner_name.strip(),
                                    "company_address": company_address.strip()
                                }
                            }
                        })
                        st.success(
                            "Registration submitted! Check your email."
                        )
                    except Exception as e:
                        st.error(f"Registration failed: {e}")
            else:
                st.warning("Please fill all registration fields.")

    # RESET PASSWORD
    with tab3:
        st.subheader("Reset Password")

        params = st.query_params
        recovery_access = params.get("recovery_access_token")
        recovery_refresh = params.get("recovery_refresh_token")
        recovery_type = params.get("recovery_type")

        if (
            recovery_access
            and recovery_refresh
            and recovery_type == "recovery"
            and not st.session_state.get("recovery_verified", False)
        ):
            try:
                supabase.auth.set_session(
                    recovery_access,
                    recovery_refresh
                )
                st.session_state["recovery_access_token"] = recovery_access
                st.session_state["recovery_refresh_token"] = recovery_refresh
                st.session_state["recovery_verified"] = True
                st.query_params.clear()
                st.rerun()
            except Exception as e:
                st.error(f"Recovery link failed: {e}")

        if st.session_state.get("recovery_verified", False):
            new_password = st.text_input(
                "New Password",
                type="password",
                key="new_password"
            )
            confirm_password = st.text_input(
                "Confirm New Password",
                type="password",
                key="confirm_password"
            )

            if st.button("Update Password"):
                if len(new_password) < 6:
                    st.error("Password must be at least 6 characters.")
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    try:
                        supabase.auth.update_user({
                            "password": new_password
                        })
                        supabase.auth.sign_out()

                        st.session_state["recovery_verified"] = False
                        st.session_state.pop("recovery_access_token", None)
                        st.session_state.pop("recovery_refresh_token", None)

                        st.success("Password updated. Please login.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Password update failed: {e}")
        else:
            st.info("Open the latest password recovery email link.")

    st.stop()
    
# --------------------------------------------------
# COMPANY DETAILS
# --------------------------------------------------
user_id = st.session_state.get("user_id")

if not user_id:
    st.error("Login session not found. Please login again.")
    st.stop()

try:
    company_response = (
        supabase.table("companies")
        .select("*")
        .eq("owner_id", user_id)
        .execute()
    )

    if company_response.data:
        company_id = company_response.data[0]["id"]
        company_name_display = company_response.data[0]["company_name"]

    else:
        metadata = st.session_state.get("user_metadata", {})
        company_name_display = metadata.get(
            "company_name", "XYZ Technology"
        )

        new_company = (
            supabase.table("companies")
            .insert({
                "company_name": company_name_display,
                "owner_id": user_id
            })
            .select("id")
            .execute()
        )

        if not new_company.data:
            st.error("Company record could not be created.")
            st.stop()

        company_id = new_company.data[0]["id"]

    st.session_state["company_id"] = company_id

except Exception as e:
    st.error(f"Company database error: {e}")
    st.stop()

# --------------------------------------------------
# SIDEBAR AND LOGOUT
# --------------------------------------------------
with st.sidebar:
    st.title("🏢 SaaS Portal")
    st.caption(company_name_display)
    st.write(st.session_state.get("user_email", ""))

    if st.button("🚪 Logout", use_container_width=True):
        try:
            supabase.auth.sign_out()
        except Exception:
            pass

        for key in [
            "logged_in",
            "user_id",
            "user_metadata",
            "user_email",
            "supabase_access_token",
            "supabase_refresh_token",
            "company_id"
        ]:
            st.session_state.pop(key, None)

        st.rerun()

    st.divider()

    page = st.radio(
        "Navigation",
        ["Dashboard", "Prediction", "History"],
        key="main_navigation"
    )

    st.divider()
    st.caption("AI Customer Churn Analytics")

# --------------------------------------------------
# DATABASE HISTORY FUNCTION
# --------------------------------------------------
def get_company_predictions():
    response = (
        supabase.table("predictions")
        .select(
            "id, customer_id, churn_prediction, risk_level, company_id, created_at"
        )
        .eq("company_id", st.session_state["company_id"])
        .order("created_at", desc=True)
        .execute()
    )

    return pd.DataFrame(response.data or [])

# --------------------------------------------------
# DASHBOARD PAGE
# --------------------------------------------------
if page == "Dashboard":

    st.title("📈 Company Dashboard")
    st.write(f"Welcome, **{company_name_display}**")

    try:
        history = get_company_predictions()

        if history.empty:
            st.info(
                "No saved predictions yet. Go to Prediction "
                "and upload a customer CSV file."
            )

        else:
            total = len(history)

            churn_values = (
                history["churn_prediction"]
                .astype(str)
                .str.strip()
                .str.lower()
            )

            churn_count = int(
                churn_values.isin(
                    ["yes", "1", "true", "churn"]
                ).sum()
            )

            active_count = total - churn_count
            churn_rate = (
                churn_count / total * 100
            ) if total else 0

            high_count = int(
                (history["risk_level"] == "High Risk").sum()
            )
            medium_count = int(
                (history["risk_level"] == "Medium Risk").sum()
            )
            low_count = int(
                (history["risk_level"] == "Low Risk").sum()
            )

            a, b, c, d = st.columns(4)

            a.metric("Saved Records", total)
            b.metric("Predicted Churn", churn_count)
            c.metric("Active Customers", active_count)
            d.metric("Churn Rate", f"{churn_rate:.1f}%")

            st.subheader("⚠️ Customer Risk Overview")

            x, y, z = st.columns(3)

            x.metric("High Risk", high_count)
            y.metric("Medium Risk", medium_count)
            z.metric("Low Risk", low_count)

            st.subheader("📊 Risk Distribution")

            fig, ax = plt.subplots()

            ax.pie(
                [high_count, medium_count, low_count],
                labels=[
                    "High Risk",
                    "Medium Risk",
                    "Low Risk"
                ],
                autopct="%1.1f%%",
                startangle=90
            )

            ax.axis("equal")
            st.pyplot(fig)
            plt.close(fig)

            st.subheader("🕒 Recent Prediction Records")
            st.dataframe(
                history.head(10),
                use_container_width=True
            )

    except Exception as e:
        st.error(f"Dashboard could not load: {e}")
    
# --------------------------------------------------
# LOAD MACHINE LEARNING MODEL
# --------------------------------------------------
@st.cache_resource
def load_model():
    if MODEL_PATH is None or COLUMNS_PATH is None:
        return None, None

    model = joblib.load(MODEL_PATH)
    columns = joblib.load(COLUMNS_PATH)

    return model, list(columns)


# --------------------------------------------------
# PREDICTION PAGE
# --------------------------------------------------
elif page == "Prediction":

    st.title("🔮 Customer Churn Prediction")

    st.write(
        "Upload customer CSV to predict churn probability "
        "and identify customers at risk."
    )

    if MODEL_PATH is None or COLUMNS_PATH is None:
        st.error(
            "Model files missing. Add churn_model.pkl and "
            "model_columns.pkl beside app.py or inside models/."
        )
        st.stop()

    try:
        model, model_columns = load_model()
    except Exception as e:
        st.error(f"Model loading failed: {e}")
        st.stop()

    if model is None:
        st.error("Machine learning model could not be loaded.")
        st.stop()

    # CSV TEMPLATE
    template = pd.DataFrame(columns=model_columns)

    st.download_button(
        "⬇️ Download CSV Column Template",
        data=template.to_csv(index=False).encode("utf-8"),
        file_name="customer_csv_template.csv",
        mime="text/csv"
    )

    # CSV UPLOAD
    uploaded_file = st.file_uploader(
        "Upload Customer CSV",
        type=["csv"],
        key="prediction_upload"
    )

    if uploaded_file is None:
        st.info("Upload your customer CSV file to start prediction.")

    else:
        try:
            raw_df = pd.read_csv(uploaded_file)
        except Exception as e:
            st.error(f"CSV reading error: {e}")
            st.stop()

        if raw_df.empty:
            st.error("The uploaded CSV file is empty.")
            st.stop()

        if len(raw_df) > 10000:
            st.error("Please upload a CSV containing up to 10,000 rows.")
            st.stop()

        st.subheader("👥 Customer Data Preview")
        st.write(f"Total uploaded records: **{len(raw_df)}**")

        st.dataframe(
            raw_df.head(10),
            use_container_width=True
        )

        # CUSTOMER ID VALIDATION
        if "customer_id" not in raw_df.columns:
            st.error("CSV must contain a customer_id column.")
            st.stop()

        # MODEL COLUMN VALIDATION
        missing_columns = [
            col for col in model_columns
            if col not in raw_df.columns
        ]

        if missing_columns:
            st.error(
                "Required model columns are missing: "
                + ", ".join(map(str, missing_columns))
            )
            st.info(
                "Upload a CSV with the same feature columns and "
                "compatible data types used to train the model."
            )
            st.stop()

        X = raw_df.reindex(columns=model_columns)

        # MACHINE LEARNING PREDICTION
        try:
            predictions = model.predict(X)

            if not hasattr(model, "predict_proba"):
                st.error(
                    "This model does not support probability prediction."
                )
                st.stop()

            probabilities_all = model.predict_proba(X)
            classes = list(model.classes_)

            churn_candidates = [
                i for i, value in enumerate(classes)
                if str(value).strip().lower()
                in ["1", "yes", "true", "churn", "churned"]
            ]

            churn_index = (
                churn_candidates[0]
                if churn_candidates
                else len(classes) - 1
            )

            probabilities = probabilities_all[:, churn_index]

        except Exception as e:
            st.error(
                "Prediction failed. Check CSV columns and data types."
            )
            st.code(str(e))
            st.stop()

        # RISK CLASSIFICATION
        def is_churn(value):
            return (
                str(value).strip().lower()
                in ["1", "yes", "true", "churn", "churned"]
            )

        def risk_level(probability):
            if probability >= 0.70:
                return "High Risk"
            elif probability >= 0.40:
                return "Medium Risk"
            return "Low Risk"

        # CREATE RESULTS
        results = raw_df.copy()

        results["Churn Prediction"] = [
            "Yes" if is_churn(value) else "No"
            for value in predictions
        ]

        results["Churn Probability (%)"] = (
            probabilities * 100
        ).round(2)

        results["Risk Level"] = [
            risk_level(float(value))
            for value in probabilities
        ]

        st.subheader("🎯 Prediction Results")

        st.dataframe(
            results,
            use_container_width=True
        )

        # PREDICTION METRICS
        total = len(results)

        churn_count = int(
            results["Churn Prediction"].eq("Yes").sum()
        )

        active_count = total - churn_count

        churn_rate = (
            churn_count / total * 100
        ) if total else 0

        a, b, c, d = st.columns(4)

        a.metric("Total Customers", total)
        b.metric("Predicted Churn", churn_count)
        c.metric("Not Churning", active_count)
        d.metric("Churn Rate", f"{churn_rate:.1f}%")

        # RISK SUMMARY
        st.subheader("⚠️ Risk Summary")

        risk_counts = (
            results["Risk Level"]
            .value_counts()
            .reindex(
                ["High Risk", "Medium Risk", "Low Risk"],
                fill_value=0
            )
        )

        x, y, z = st.columns(3)

        x.metric("High Risk", int(risk_counts["High Risk"]))
        y.metric("Medium Risk", int(risk_counts["Medium Risk"]))
        z.metric("Low Risk", int(risk_counts["Low Risk"]))

        # RISK CHART
        st.subheader("📊 Risk Distribution")

        fig, ax = plt.subplots()

        ax.pie(
            risk_counts.values,
            labels=risk_counts.index,
            autopct="%1.1f%%",
            startangle=90
        )

        ax.axis("equal")
        st.pyplot(fig)
        plt.close(fig)

        # DOWNLOAD RESULTS
        st.download_button(
            "⬇️ Download Prediction Results",
            data=results.to_csv(index=False).encode("utf-8"),
            file_name="churn_predictions.csv",
            mime="text/csv"
)

# ===============================
# PART 4: PREDICTION HISTORY
# ===============================

elif page == "History":

    st.title("📜 Prediction History")
    st.caption("View and manage your company's previous churn predictions.")

    try:
        history_response = (
            supabase.table("predictions")
            .select("*")
            .eq("company_id", company_id)
            .order("created_at", desc=True)
            .execute()
        )

        history_data = history_response.data

        if history_data:

            history_df = pd.DataFrame(history_data)

            st.subheader("All Saved Predictions")

            search_customer = st.text_input(
                "🔍 Search Customer ID",
                placeholder="Enter customer ID"
            )

            filtered_df = history_df.copy()

            if search_customer:
                if "customer_id" in filtered_df.columns:
                    filtered_df = filtered_df[
                        filtered_df["customer_id"]
                        .astype(str)
                        .str.contains(
                            search_customer,
                            case=False,
                            na=False
                        )
                    ]

            st.write(
                f"Total Records: {len(filtered_df)}"
            )

            st.dataframe(
                filtered_df,
                use_container_width=True,
                hide_index=True
            )

            csv_data = filtered_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="📥 Download History CSV",
                data=csv_data,
                file_name="churn_prediction_history.csv",
                mime="text/csv",
                use_container_width=True
            )

        else:
            st.info(
                "No prediction history available yet."
            )

    except Exception as e:
        st.error(
            f"Could not load prediction history: {e}"
        )


# ===============================
# END OF APPLICATION
# ===============================

st.divider()

st.caption(
    "AI-Powered Customer Churn Prediction | "
    "Final Year Project"
)


from pathlib import Path
import joblib
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import matplotlib.pyplot as plt
from supabase import create_client

st.set_page_config(
    page_title="Customer Churn Prediction",
    page_icon="📊",
    layout="wide"
)

# SUPABASE CONNECTION
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

# RESTORE LOGIN OR RECOVERY SESSION
if st.session_state.get("recovery_verified"):
    access_token = st.session_state.get("recovery_access_token")
    refresh_token = st.session_state.get("recovery_refresh_token")
else:
    access_token = st.session_state.get("supabase_access_token")
    refresh_token = st.session_state.get("supabase_refresh_token")

if access_token and refresh_token:
    try:
        supabase.auth.set_session(access_token, refresh_token)
    except Exception:
        if st.session_state.get("recovery_verified"):
            st.session_state["recovery_verified"] = False
            st.session_state.pop("recovery_access_token", None)
            st.session_state.pop("recovery_refresh_token", None)
        else:
            st.session_state["logged_in"] = False
            st.session_state.pop("supabase_access_token", None)
            st.session_state.pop("supabase_refresh_token", None)


# PASSWORD RECOVERY LINK HANDLING
def capture_recovery_tokens():
    components.html(
        """
        <script>
        const hash = window.parent.location.hash;

        if (hash && hash.includes("access_token=")) {
            const params = new URLSearchParams(hash.substring(1));

            const access = params.get("access_token");
            const refresh = params.get("refresh_token");
            const type = params.get("type");

            if (access && refresh && type === "recovery") {
                const url = new URL(window.parent.location.href);
                url.hash = "";

                url.searchParams.set("recovery_access_token", access);
                url.searchParams.set("recovery_refresh_token", refresh);
                url.searchParams.set("recovery_type", type);

                window.parent.location.replace(url.toString());
            }
        }
        </script>
        """,
        height=0
    )


capture_recovery_tokens()

# MODEL FILE PATHS
ROOT = Path(__file__).resolve().parent


def find_model_file(filename):
    for candidate in (ROOT / filename, ROOT / "models" / filename):
        if candidate.exists():
            return candidate
    return None


MODEL_PATH = find_model_file("churn_model.pkl")
COLUMNS_PATH = find_model_file("model_columns.pkl")


# APP HEADER
st.title("📊 AI-Powered Customer Churn Prediction")
st.caption(
    "Final-year project prototype | Upload a customer CSV to estimate churn risk."
)
st.warning(
    "Predictions are estimates, not guarantees. "
    "Use columns compatible with the training dataset."
)
st.subheader("🏢 Company Portal")


# LOGIN / REGISTER / RESET PASSWORD
if not st.session_state.get("logged_in", False):

    tab1, tab2, tab3 = st.tabs(
        ["Login", "Register", "Reset Password"]
    )

    # LOGIN TAB
    with tab1:
        st.subheader("Company Login")

        login_email = st.text_input(
            "Enter Email",
            key="login_email"
        )

        login_password = st.text_input(
            "Enter Password",
            type="password",
            key="login_password"
        )

        if st.button("Login"):
            if login_email.strip() and login_password:
                try:
                    response = supabase.auth.sign_in_with_password({
                        "email": login_email.strip(),
                        "password": login_password
                    })

                    if response.session is None:
                        st.error(
                            "Please verify your email before logging in."
                        )
                    else:
                        st.session_state["supabase_access_token"] = (
                            response.session.access_token
                        )
                        st.session_state["supabase_refresh_token"] = (
                            response.session.refresh_token
                        )

                        st.session_state["logged_in"] = True
                        st.session_state["user_id"] = response.user.id
                        st.session_state["user_metadata"] = (
                            response.user.user_metadata or {}
                        )
                        st.session_state["user_email"] = login_email.strip()

                        st.success("Login successful!")
                        st.rerun()

                except Exception as e:
                    st.error(f"Login failed: {e}")
            else:
                st.warning("Please enter email and password.")

        if st.button("Forgot Password"):
            if login_email.strip():
                try:
                    supabase.auth.reset_password_for_email(
                        login_email.strip(),
                        options={
                            "redirect_to": (
                                "https://churn-prediction-app-azns7bm2lq8q6h4l3jpzyu.streamlit.app/"
                            )
                        }
                    )
                    st.success(
                        "Password reset link sent to your email!"
                    )
                except Exception as e:
                    st.error(f"Password reset failed: {e}")
            else:
                st.warning("Please enter your email first.")

    # REGISTER TAB
    with tab2:
        st.subheader("Company Registration")

        company_name = st.text_input("Company Name")
        owner_name = st.text_input("Owner Name")
        company_email = st.text_input("Email")
        company_password = st.text_input(
            "Password",
            type="password"
        )
        company_address = st.text_area("Company Address")

        if st.button("Register Company"):
            if (
                company_name
                and owner_name
                and company_email
                and company_password
                and company_address
            ):
                try:
                    response = supabase.auth.sign_up({
                        "email": company_email.strip(),
                        "password": company_password,
                        "options": {
                            "data": {
                                "company_name": company_name,
                                "owner_name": owner_name,
                                "company_address": company_address
                            }
                        }
                    })

                    st.success(
                        "Registration successful! Check your email."
                    )

                except Exception as e:
                    st.error(f"Registration failed: {e}")
            else:
                st.warning("Please fill all fields.")

    # RESET PASSWORD TAB
    with tab3:
        st.subheader("Reset Password")

        params = st.query_params

        access_token = params.get("recovery_access_token")
        refresh_token = params.get("recovery_refresh_token")
        recovery_type = params.get("recovery_type")

        if (
            access_token
            and refresh_token
            and recovery_type == "recovery"
            and not st.session_state.get("recovery_verified", False)
        ):
            try:
                supabase.auth.set_session(
                    access_token,
                    refresh_token
                )

                st.session_state["recovery_access_token"] = access_token
                st.session_state["recovery_refresh_token"] = refresh_token
                st.session_state["recovery_verified"] = True

                st.query_params.clear()
                st.rerun()

            except Exception as e:
                st.error(f"Recovery failed: {e}")

        if st.session_state.get("recovery_verified", False):

            new_password = st.text_input(
                "New Password",
                type="password",
                key="new_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                key="confirm_password"
            )

            if st.button("Update Password"):
                if len(new_password) < 6:
                    st.error(
                        "Password must be at least 6 characters."
                    )
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    try:
                        supabase.auth.update_user({
                            "password": new_password
                        })

                        supabase.auth.sign_out()

                        st.session_state["recovery_verified"] = False
                        st.session_state.pop(
                            "recovery_access_token", None
                        )
                        st.session_state.pop(
                            "recovery_refresh_token", None
                        )

                        st.success(
                            "Password updated successfully! Please login."
                        )
                        st.rerun()

                    except Exception as e:
                        st.error(f"Password update failed: {e}")
        else:
            st.info(
                "Open the latest password recovery email link."
            )

    st.stop()


# COMPANY DASHBOARD
st.subheader("🏢 Company Dashboard")
st.write(
    f"Logged in: {st.session_state.get('user_email', '')}"
)

user_id = st.session_state.get("user_id")

# FIND OR CREATE COMPANY
try:
    company_response = (
        supabase.table("companies")
        .select("*")
        .eq("owner_id", user_id)
        .execute()
    )

    if company_response.data:
        company_id = company_response.data[0]["id"]
        st.session_state["company_id"] = company_id

    else:
        company_name = (
            st.session_state.get("user_metadata", {}).get("company_name")
            or "XYZ Technology"
        )

        new_company = (
            supabase.table("companies")
            .insert({
                "company_name": company_name,
                "owner_id": user_id
            })
            .select("*")
            .execute()
        )

        if new_company.data:
            company_id = new_company.data[0]["id"]
            st.session_state["company_id"] = company_id
            st.success("Company registered successfully!")
        else:
            st.error("Company record could not be created.")
            st.stop()

except Exception as e:
    st.error(f"Company database error: {e}")
    st.stop()


# LOGOUT
if st.button("🚪 Logout"):
    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    for key in [
        "logged_in",
        "user_id",
        "user_metadata",
        "user_email",
        "supabase_access_token",
        "supabase_refresh_token",
        "company_id"
    ]:
        st.session_state.pop(key, None)

    st.rerun()
    # PROFESSIONAL SIDEBAR NAVIGATION

st.sidebar.title("🏢 SaaS Portal")
st.sidebar.caption("Customer Churn Prediction")

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Prediction", "History"]
)

st.sidebar.divider()
st.sidebar.info("AI-Powered Customer Churn Prediction")

# PROFESSIONAL DASHBOARD DESIGN

st.markdown("""
<style>
    .stApp {
        background-color: #0E1117;
    }

    [data-testid="stSidebar"] {
        background-color: #161B22;
    }

    [data-testid="stMetric"] {
        background-color: #1C2533;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #303B4B;
    }

    h1, h2, h3 {
        color: #58A6FF;
    }

    .stButton button {
        border-radius: 8px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# LOAD MACHINE LEARNING MODEL
@st.cache_resource
def load_model():
    if MODEL_PATH is None or COLUMNS_PATH is None:
        return None, None

    return (
        joblib.load(MODEL_PATH),
        joblib.load(COLUMNS_PATH)
    )


model, model_columns = load_model()

if model is None:
    st.error(
        "Trained model files were not found. Add both "
        "churn_model.pkl and model_columns.pkl either "
        "beside app.py or inside a models/ folder."
    )
    st.stop()


# CSV UPLOAD
uploaded_file = st.file_uploader(
    "Upload customer CSV",
    type=["csv"]
)

if uploaded_file is None:
    st.info(
        "Upload a CSV file to see customer preview and predictions."
    )
    st.subheader("Project Workflow")
    st.write(
        "CSV upload → preprocessing → ML prediction → "
        "risk summary → downloadable results"
    )
    st.stop()


try:
    raw_df = pd.read_csv(uploaded_file)
except Exception as exc:
    st.error(f"Could not read CSV: {exc}")
    st.stop()


if raw_df.empty:
    st.error("The uploaded CSV is empty.")
    st.stop()


st.subheader("👥 Customer Data Preview")
st.dataframe(raw_df.head(10), use_container_width=True)


# PREPROCESSING
X = raw_df.reindex(columns=model_columns)


# PREDICTION
try:
    predictions = model.predict(X)
    probabilities_all = model.predict_proba(X)

    classes = list(model.classes_)

    if 1 in classes:
        churn_index = classes.index(1)
    else:
        churn_index = len(classes) - 1

    probabilities = probabilities_all[:, churn_index]

except Exception as exc:
    st.error(
        "Prediction failed. The uploaded CSV must contain "
        "the same feature columns and compatible data types "
        "as the training dataset."
    )
    st.code(str(exc))
    st.stop()


# RISK LEVEL
def risk_level(probability):
    if probability >= 0.70:
        return "High Risk"

    if probability >= 0.40:
        return "Medium Risk"

    return "Low Risk"


# RESULTS
results = raw_df.copy()

results["Churn Prediction"] = [
    "Yes" if int(p) == 1 else "No"
    for p in predictions
]

results["Churn Probability (%)"] = (
    probabilities * 100
).round(2)

results["Risk Level"] = [
    risk_level(float(p))
    for p in probabilities
]


st.subheader("🔮 Prediction Results")
st.dataframe(results, use_container_width=True)


# SAVE PREDICTIONS
if st.button("Save Predictions"):

    if "customer_id" not in results.columns:
        st.error(
            "CSV must contain a customer_id column."
        )
    else:
        try:
            company_id = st.session_state.get("company_id")

            if not company_id:
                st.error("Company ID is missing. Please login again.")
                st.stop()

            save_data = pd.DataFrame({
                "customer_id": results["customer_id"].astype(str),
                "churn_prediction": results["Churn Prediction"].astype(str),
                "risk_level": results["Risk Level"].astype(str),
                "company_id": company_id
            })

            supabase.table("predictions").insert(
                save_data.to_dict("records"),
                returning="minimal"
            ).execute()

            st.success("Predictions saved successfully!")

        except Exception as e:
            st.error(f"Could not save predictions: {e}")


# DASHBOARD METRICS
total = len(results)
churn_count = int((predictions == 1).sum())
active_count = total - churn_count

churn_rate = (
    churn_count / total * 100
) if total else 0.0


a, b, c, d = st.columns(4)

a.metric("Total Customers", total)
b.metric("Predicted Churn", churn_count)
c.metric("Predicted Not Churning", active_count)
d.metric("Predicted Churn Rate", f"{churn_rate:.1f}%")


# RISK SUMMARY
st.subheader("⚠️ Risk Summary")

risk_counts = results["Risk Level"].value_counts().reindex(
    ["High Risk", "Medium Risk", "Low Risk"],
    fill_value=0
)

r1, r2, r3 = st.columns(3)

r1.metric("High Risk", int(risk_counts["High Risk"]))
r2.metric("Medium Risk", int(risk_counts["Medium Risk"]))
r3.metric("Low Risk", int(risk_counts["Low Risk"]))


# RISK DISTRIBUTION CHART
st.subheader("📈 Risk Distribution")

fig, ax = plt.subplots()

ax.pie(
    risk_counts.values,
    labels=risk_counts.index,
    autopct="%1.1f%%",
    startangle=90
)

ax.axis("equal")
st.pyplot(fig)
plt.close(fig)


# DOWNLOAD RESULTS
st.download_button(
    "⬇️ Download prediction results (CSV)",
    data=results.to_csv(index=False).encode("utf-8"),
    file_name="churn_predictions.csv",
    mime="text/csv"
        )


 
