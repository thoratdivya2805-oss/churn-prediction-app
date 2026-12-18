
from pathlib import Path
import joblib
import re
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import matplotlib.pyplot as plt
from supabase import create_client

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AI Customer Churn SaaS",
    page_icon="📊",
    layout="wide"
)

# ==========================================
# PROFESSIONAL DESIGN
# ==========================================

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

# ==========================================
# SUPABASE CONNECTION
# ==========================================

supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

# ==========================================
# RESTORE AUTH SESSION
# ==========================================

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
        st.session_state["logged_in"] = False
        st.session_state.pop("supabase_access_token", None)
        st.session_state.pop("supabase_refresh_token", None)

# ==========================================
# PASSWORD RECOVERY TOKEN CAPTURE
# ==========================================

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

# ==========================================
# MODEL FILE PATHS
# ==========================================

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

# ==========================================
# LOAD MACHINE LEARNING MODEL
# ==========================================

@st.cache_resource
def load_model():

    if MODEL_PATH is None or COLUMNS_PATH is None:
        return None, None

    model = joblib.load(MODEL_PATH)
    columns = joblib.load(COLUMNS_PATH)

    return model, list(columns)

# ==========================================
# APP HEADER
# ==========================================

st.title("📊 AI-Powered Customer Churn Prediction")
st.caption("Smart SaaS Platform | Customer Retention Analytics")
st.divider()

# ==========================================
# LOGIN / REGISTER / RESET PASSWORD
# ==========================================

if not st.session_state.get("logged_in", False):

    st.subheader("🏢 Company Portal")

    tab1, tab2, tab3 = st.tabs([
        "Login",
        "Register",
        "Reset Password"
    ])

    # ======================================
    # LOGIN
    # ======================================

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

        # FORGOT PASSWORD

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

                    st.success(
                        "Password reset link sent. Check your email."
                    )

                except Exception as e:

                    st.error(f"Password reset failed: {e}")

            else:

                st.warning("Enter your email first.")

    # ======================================
    # REGISTER
    # ======================================

    with tab2:

        st.subheader("New Company Registration")

        company_name = st.text_input(
            "Company Name",
            key="reg_company"
        )

        owner_name = st.text_input(
            "Owner Name",
            key="reg_owner"
        )

        company_email = st.text_input(
            "Company Email",
            key="reg_email"
        )

        company_password = st.text_input(
            "Create Password",
            type="password",
            key="reg_password"
        )

        company_address = st.text_area(
            "Company Address",
            key="reg_address"
        )

        if st.button(
            "Register Company",
            use_container_width=True
        ):

            if all([
                company_name.strip(),
                owner_name.strip(),
                company_email.strip(),
                company_password,
                company_address.strip()
            ]):

                if len(company_password) < 6:

                    st.error(
                        "Password must contain at least 6 characters."
                    )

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

    # ======================================
    # RESET PASSWORD
    # ======================================

    with tab3:

        st.subheader("Reset Password")

        recovery_access = st.query_params.get(
            "recovery_access_token"
        )

        recovery_refresh = st.query_params.get(
            "recovery_refresh_token"
        )

        recovery_type = st.query_params.get(
            "recovery_type"
        )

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

                        for key in [
                            "recovery_verified",
                            "recovery_access_token",
                            "recovery_refresh_token",
                            "supabase_access_token",
                            "supabase_refresh_token",
                            "logged_in",
                            "user_id"
                        ]:
                            st.session_state.pop(key, None)

                        st.success("Password updated. Please login.")
                        st.rerun()

                    except Exception as e:

                        st.error(f"Password update failed: {e}")

        else:

            st.info("Open the latest password recovery email link.")

    st.stop()


# -----------------------------------------
# COMPANY DATABASE
# -----------------------------------------

user_id = st.session_state.get("user_id")

if not user_id:
    st.error("User session not found. Please login again.")
    st.stop()

company_name = st.session_state.get("company_name", "")

try:
    company_response = (
        supabase.table("companies")
        .select("id, company_name")
        .eq("owner_id", user_id)
        .limit(1)
        .execute()
    )

    if company_response.data:
        company_id = company_response.data[0]["id"]
        company_name = company_response.data[0]["company_name"]

    else:
        if not company_name:
            company_name = st.session_state.get("email", "My Company").split("@")[0]

        new_company = (
            supabase.table("companies")
            .insert({
                "owner_id": user_id,
                "company_name": company_name
            })
            .select("id")
            .execute()
        )

        company_id = new_company.data[0]["id"]

    st.session_state["company_id"] = company_id
    st.session_state["company_name"] = company_name

except Exception as e:
    st.error(f"Company database error: {e}")
    st.stop()


# -----------------------------------------
# SIDEBAR
# -----------------------------------------

st.sidebar.title("🏢 Company Panel")
st.sidebar.write(f"Company: {company_name}")
st.sidebar.write(f"Email: {st.session_state.get('email', '')}")

page = st.sidebar.radio(
    "Select Page",
    ["Dashboard", "Prediction", "History"]
)

if st.sidebar.button("Logout"):
    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    for key in list(st.session_state.keys()):
        del st.session_state[key]

    st.rerun()


# -----------------------------------------
# GET COMPANY PREDICTIONS
# -----------------------------------------

def get_company_predictions():

    response = (
        supabase.table("predictions")
        .select(
            "id, customer_id, churn_prediction, "
            "risk_level, company_id, created_at"
        )
        .eq("company_id", st.session_state["company_id"])
        .order("created_at", desc=True)
        .execute()
    )

    return pd.DataFrame(response.data)


# -----------------------------------------
# DASHBOARD
# -----------------------------------------

if page == "Dashboard":

    st.title("📊 Company Dashboard")
    st.write("Customer Churn Prediction Overview")

    try:
        history_df = get_company_predictions()

        if history_df.empty:
            st.info("No prediction records available yet.")

        else:
            total_customers = len(history_df)

            churned = (
                history_df["churn_prediction"]
                .astype(str)
                .str.lower()
                .isin(["yes", "1", "true"])
                .sum()
            )

            safe_customers = total_customers - churned

            col1, col2, col3 = st.columns(3)

            col1.metric("Total Customers", total_customers)
            col2.metric("Churn Customers", int(churned))
            col3.metric("Safe Customers", int(safe_customers))

            st.subheader("Churn Overview")

            chart_data = pd.DataFrame({
                "Category": ["Churn", "Safe"],
                "Customers": [int(churned), int(safe_customers)]
            })

            st.bar_chart(
                chart_data.set_index("Category")
            )

            st.subheader("Recent Predictions")
            st.dataframe(history_df, use_container_width=True)

    except Exception as e:
        st.error(f"Dashboard error: {e}")
        
elif page == "Prediction":

    st.title("🤖 Universal Customer Churn Prediction")
    st.write(
        "Upload your company customer CSV file. "
        "The system automatically maps customer columns "
        "and generates churn predictions."
    )

    uploaded_file = st.file_uploader(
        "Upload Customer CSV File",
        type=["csv"],
        key="universal_csv"
    )

    if uploaded_file is not None:

        try:
            input_df = pd.read_csv(uploaded_file)
            original_input_df = input_df.copy()

            if input_df.empty:
                st.error("Uploaded CSV is empty.")
                st.stop()

            st.subheader("Uploaded Customer Data")
            st.dataframe(
                input_df.head(),
                use_container_width=True
            )

            model, model_columns = load_model()

            if model is None or model_columns is None:
                st.error("Model files are missing or could not load.")
                st.stop()
                
            # ----------------------------------
            # UNIVERSAL AUTO + MANUAL CSV MAPPING
            # ----------------------------------

            def normalize_name(name):
                return re.sub(
                    r"[^a-z0-9]",
                    "",
                    str(name).strip().lower()
                )

            aliases = {
                # Customer ID
                "customerid": "customer_id",
                "clientid": "customer_id",
                "userid": "customer_id",
                "accountid": "customer_id",
                "subscriberid": "customer_id",
                "customernumber": "customer_id",
                "clientcode": "customer_id",

                # Gender
                "gender": "gender",
                "sex": "gender",

                # Senior Citizen
                "seniorcitizen": "SeniorCitizen",
                "isseniorcitizen": "SeniorCitizen",
                "senior": "SeniorCitizen",
                "elderly": "SeniorCitizen",

                # Partner
                "partner": "Partner",
                "haspartner": "Partner",
                "maritalpartner": "Partner",

                # Dependents
                "dependents": "Dependents",
                "hasdependents": "Dependents",
                "dependent": "Dependents",

                # Tenure
                "tenure": "tenure",
                "tenuremonths": "tenure",
                "monthsactive": "tenure",
                "monthscustomer": "tenure",
                "subscriptionduration": "tenure",
                "subscriptiondurationmonths": "tenure",
                "monthswithcompany": "tenure",
                "customerlifetime": "tenure",

                # Phone
                "phoneservice": "PhoneService",
                "hasphoneservice": "PhoneService",
                "mobilephone": "PhoneService",
                "multiplelines": "MultipleLines",
                "multilines": "MultipleLines",
                "numberoflines": "MultipleLines",

                # Internet
                "internetservice": "InternetService",
                "internettype": "InternetService",
                "internetprovider": "InternetService",

                # Online Services
                "onlinesecurity": "OnlineSecurity",
                "securityservice": "OnlineSecurity",
                "onlinebackup": "OnlineBackup",
                "backupservice": "OnlineBackup",
                "deviceprotection": "DeviceProtection",
                "protectionservice": "DeviceProtection",
                "techsupport": "TechSupport",
                "technicalsupport": "TechSupport",
                "streamingtv": "StreamingTV",
                "tvstreaming": "StreamingTV",
                "streamingmovies": "StreamingMovies",
                "moviestreaming": "StreamingMovies",

                # Contract
                "contract": "Contract",
                "contracttype": "Contract",
                "subscriptiontype": "Contract",
                "billingcontract": "Contract",

                # Billing
                "paperlessbilling": "PaperlessBilling",
                "electronicbilling": "PaperlessBilling",
                "paymentmethod": "PaymentMethod",
                "paymenttype": "PaymentMethod",
                "paymentmode": "PaymentMethod",

                # Charges
                "monthlycharges": "MonthlyCharges",
                "monthlycharge": "MonthlyCharges",
                "monthlyfees": "MonthlyCharges",
                "monthlybill": "MonthlyCharges",
                "totalcharges": "TotalCharges",
                "totalcharge": "TotalCharges",
                "totalbilling": "TotalCharges"
            }

            # AUTOMATIC MAPPING

            rename_map = {}

            for col in input_df.columns:
                normalized = normalize_name(col)

                if normalized in aliases:
                    target = aliases[normalized]

                    if target not in rename_map.values():
                        rename_map[col] = target

            input_df = input_df.rename(columns=rename_map)

            # ----------------------------------
            # MANUAL MAPPING FOR UNRECOGNIZED COLUMNS
            # ----------------------------------

            mapping_targets = [
                "gender",
                "SeniorCitizen",
                "Partner",
                "Dependents",
                "tenure",
                "PhoneService",
                "MultipleLines",
                "InternetService",
                "OnlineSecurity",
                "OnlineBackup",
                "DeviceProtection",
                "TechSupport",
                "StreamingTV",
                "StreamingMovies",
                "Contract",
                "PaperlessBilling",
                "PaymentMethod",
                "MonthlyCharges",
                "TotalCharges"
            ]

            missing_for_mapping = [
                col for col in mapping_targets
                if col not in input_df.columns
            ]

            if missing_for_mapping:

                st.warning(
                    "Some customer columns need manual mapping."
                )

                with st.expander(
                    "🔧 Map Your CSV Columns",
                    expanded=True
                ):

                    used_columns = set()

                    for target in mapping_targets:
                        if target in input_df.columns:
                            used_columns.add(target)

                    manual_rename_map = {}

                    for target in missing_for_mapping:

                        available_columns = [
                            col for col in input_df.columns
                            if col not in used_columns
                        ]

                        selected_column = st.selectbox(
                            f"Select CSV column for {target}",
                            ["-- Select column --"] + available_columns,
                            key=f"manual_mapping_{target}"
                        )

                        if selected_column != "-- Select column --":
                            manual_rename_map[selected_column] = target
                            used_columns.add(selected_column)

                    if manual_rename_map:
                        input_df = input_df.rename(
                            columns=manual_rename_map
                        )

            # ----------------------------------
            # CUSTOMER ID
            # ----------------------------------

            if "customer_id" not in input_df.columns:

                input_df["customer_id"] = [
                    f"CSV_Customer_{i+1}"
                    for i in range(len(input_df))
                ]

            else:
                input_df["customer_id"] = (
                    input_df["customer_id"]
                    .fillna("")
                    .astype(str)
                )

                empty_ids = input_df["customer_id"].str.strip() == ""

                input_df.loc[empty_ids, "customer_id"] = [
                    f"CSV_Customer_{i+1}"
                    for i in range(empty_ids.sum())
                ]

            # ----------------------------------
            # REQUIRED ORIGINAL COLUMNS
            # ----------------------------------

            required_columns = [
                "gender",
                "SeniorCitizen",
                "Partner",
                "Dependents",
                "tenure",
                "PhoneService",
                "MultipleLines",
                "InternetService",
                "OnlineSecurity",
                "OnlineBackup",
                "DeviceProtection",
                "TechSupport",
                "StreamingTV",
                "StreamingMovies",
                "Contract",
                "PaperlessBilling",
                "PaymentMethod",
                "MonthlyCharges",
                "TotalCharges"
            ]

            missing = [
                col for col in required_columns
                if col not in input_df.columns
            ]

            if missing:
                st.error(
                    "Required customer information is missing: "
                    + ", ".join(missing)
                )

                st.info(
                    "Please upload a CSV containing equivalent "
                    "customer information. Different column names "
                    "are supported through the mapping system."
                )
                st.stop()
                
            # ----------------------------------
            # PREPARE CUSTOMER FEATURES
            # ----------------------------------

            X_raw = input_df[required_columns].copy()

            numeric_columns = [
                "tenure",
                "MonthlyCharges",
                "TotalCharges"
            ]

            for col in numeric_columns:
                X_raw[col] = pd.to_numeric(
                    X_raw[col],
                    errors="coerce"
                )

            zero_tenure = X_raw["tenure"] == 0

            X_raw.loc[
                zero_tenure & X_raw["TotalCharges"].isna(),
                "TotalCharges"
            ] = 0

            if X_raw[numeric_columns].isna().any().any():
                st.error(
                    "Some numerical customer values are missing "
                    "or invalid. Please correct the CSV."
                )
                st.stop()

            # ----------------------------------
            # CATEGORICAL VALUE STANDARDIZATION
            # ----------------------------------

            category_columns = [
                "gender", "Partner", "Dependents",
                "PhoneService", "MultipleLines",
                "InternetService", "OnlineSecurity",
                "OnlineBackup", "DeviceProtection",
                "TechSupport", "StreamingTV",
                "StreamingMovies", "Contract",
                "PaperlessBilling", "PaymentMethod"
            ]

            allowed_values = {
                "gender": {
                    "male": "Male", "m": "Male",
                    "female": "Female", "f": "Female"
                },
                "Partner": {
                    "yes": "Yes", "y": "Yes", "1": "Yes",
                    "true": "Yes", "no": "No", "n": "No",
                    "0": "No", "false": "No"
                },
                "Dependents": {
                    "yes": "Yes", "y": "Yes", "1": "Yes",
                    "true": "Yes", "no": "No", "n": "No",
                    "0": "No", "false": "No"
                },
                "PhoneService": {
                    "yes": "Yes", "y": "Yes", "1": "Yes",
                    "no": "No", "n": "No", "0": "No"
                },
                "MultipleLines": {
                    "yes": "Yes", "no": "No",
                    "nophoneservice": "No phone service",
                    "none": "No phone service"
                },
                "InternetService": {
                    "dsl": "DSL",
                    "fiberoptic": "Fiber optic",
                    "fibreoptic": "Fiber optic",
                    "no": "No", "none": "No",
                    "nointernet": "No"
                },
                "OnlineSecurity": {
                    "yes": "Yes", "no": "No",
                    "nointernetservice": "No internet service",
                    "none": "No internet service"
                },
                "OnlineBackup": {
                    "yes": "Yes", "no": "No",
                    "nointernetservice": "No internet service",
                    "none": "No internet service"
                },
                "DeviceProtection": {
                    "yes": "Yes", "no": "No",
                    "nointernetservice": "No internet service",
                    "none": "No internet service"
                },
                "TechSupport": {
                    "yes": "Yes", "no": "No",
                    "nointernetservice": "No internet service",
                    "none": "No internet service"
                },
                "StreamingTV": {
                    "yes": "Yes", "no": "No",
                    "nointernetservice": "No internet service",
                    "none": "No internet service"
                },
                "StreamingMovies": {
                    "yes": "Yes", "no": "No",
                    "nointernetservice": "No internet service",
                    "none": "No internet service"
                },
                "Contract": {
                    "monthtomonth": "Month-to-month",
                    "monthly": "Month-to-month",
                    "oneyear": "One year",
                    "annual": "One year",
                    "twoyear": "Two year",
                    "biennial": "Two year"
                },
                "PaperlessBilling": {
                    "yes": "Yes", "no": "No",
                    "1": "Yes", "0": "No",
                    "true": "Yes", "false": "No"
                },
                "PaymentMethod": {
                    "electroniccheck": "Electronic check",
                    "echeck": "Electronic check",
                    "mailedcheck": "Mailed check",
                    "banktransferautomatic": "Bank transfer (automatic)",
                    "banktransfer": "Bank transfer (automatic)",
                    "creditcardautomatic": "Credit card (automatic)",
                    "creditcard": "Credit card (automatic)"
                }
            }

            # SeniorCitizen conversion

            senior_map = {
                "1": 1, "1.0": 1,
                "yes": 1, "true": 1,
                "0": 0, "0.0": 0,
                "no": 0, "false": 0
            }

            X_raw["SeniorCitizen"] = (
                X_raw["SeniorCitizen"]
                .astype(str)
                .str.strip()
                .str.lower()
                .map(senior_map)
            )

            if X_raw["SeniorCitizen"].isna().any():
                st.error(
                    "Invalid SeniorCitizen values. Use Yes/No or 1/0."
                )
                st.stop()

            # Standardize categorical values

            for col in category_columns:

                if X_raw[col].isna().any():
                    st.error(f"Missing values found in {col}.")
                    st.stop()

                normalized = (
                    X_raw[col].astype(str)
                    .str.strip()
                    .str.lower()
                    .str.replace(
                        r"[^a-z0-9]", "", regex=True
                    )
                )

                lookup = {
                    re.sub(
                        r"[^a-z0-9]", "", key.lower()
                    ): value
                    for key, value in allowed_values[col].items()
                }

                X_raw[col] = normalized.map(lookup)

                if X_raw[col].isna().any():
                    st.error(
                        f"Unsupported values found in {col}. "
                        "Please check the uploaded CSV."
                    )
                    st.stop()
                    
                    # ----------------------------------
            # CREATE MODEL FEATURES
            # ----------------------------------

            X_raw["SeniorCitizen"] = (
                X_raw["SeniorCitizen"].astype(int)
            )

            categorical_features = X_raw[
                category_columns
            ]

            numeric_features = X_raw[
                numeric_columns
            ]

            encoded_features = pd.get_dummies(
                categorical_features,
                dtype=int
            )
        
            X = pd.concat(
                [numeric_features, encoded_features],
                axis=1
            )

            # Exact model feature alignment
            X = X.reindex(
                columns=model_columns,
                fill_value=0
            )

            X = X.astype(float)

            if X.shape[1] != len(model_columns):
                st.error("Model feature mismatch.")
                st.stop()

            # ----------------------------------
            # MACHINE LEARNING PREDICTION
            # ----------------------------------

            predictions = model.predict(X)

            if not hasattr(model, "predict_proba"):
                st.error(
                    "Model does not support probability prediction."
                )
                st.stop()

            probabilities = model.predict_proba(X)

            classes = list(model.classes_)

            positive_index = next(
                (
                    i for i, value in enumerate(classes)
                    if str(value).strip().lower()
                    in ["1", "yes", "true"]
                ),
                None
            )

            if positive_index is None:
                st.error(
                    "Churn class not identified in the model."
                )
                st.stop()

            churn_probability = (
                probabilities[:, positive_index] * 100
            )

            # ----------------------------------
            # RESULT GENERATION
            # ----------------------------------
            results = original_input_df.copy()
            results["customer_id"] = input_df["customer_id"]
            
            results["Churn Prediction"] = [
                "Yes"
                if str(value).strip().lower()
                in ["1", "yes", "true"]
                else "No"
                for value in predictions
            ]

            results["Churn Probability (%)"] = (
                churn_probability.round(2)
            )

            results["Risk Level"] = [
                "High" if p >= 70
                else "Medium" if p >= 40
                else "Low"
                for p in churn_probability
            ]

            st.session_state["prediction_results"] = results

            # ----------------------------------
            # DISPLAY RESULTS
            # ----------------------------------

            st.success(
                "Customer churn prediction completed successfully!"
            )

            st.subheader("📊 Prediction Results")

            st.dataframe(
                results,
                use_container_width=True
            )

            total = len(results)

            churn_count = (
                results["Churn Prediction"] == "Yes"
            ).sum()

            safe_count = total - churn_count

            col1, col2, col3 = st.columns(3)

            col1.metric("Total Customers", total)
            col2.metric("Churn Customers", int(churn_count))
            col3.metric("Safe Customers", int(safe_count))

            st.subheader("Churn Risk Distribution")

            risk_counts = (
                results["Risk Level"]
                .value_counts()
                .reindex(
                    ["High", "Medium", "Low"],
                    fill_value=0
                )
            )

            st.bar_chart(risk_counts)

            # ----------------------------------
            # SAVE PREDICTIONS TO SUPABASE
            # ----------------------------------

            st.subheader("💾 Save Predictions")

            if st.button(
                "Save Prediction",
                use_container_width=True
            ):

                try:

                    save_data = results[
                        [
                            "customer_id",
                            "Churn Prediction",
                            "Risk Level"
                        ]
                    ].copy()

                    save_data = save_data.rename(
                        columns={
                            "Churn Prediction": "churn_prediction",
                            "Risk Level": "risk_level"
                        }
                    )

                    save_data["company_id"] = (
                        st.session_state["company_id"]
                    )

                    records = save_data.to_dict("records")

                    supabase.table("predictions").insert(
                        records,
                        returning="minimal"
                    ).execute()

                    st.success(
                        "Predictions saved successfully!"
                    )

                except Exception as e:
                    st.error(
                        f"Unable to save predictions: {e}"
                    )

            # ----------------------------------
            # DOWNLOAD RESULTS
            # ----------------------------------

            csv_data = results.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="⬇️ Download Prediction Results",
                data=csv_data,
                file_name="churn_prediction_results.csv",
                mime="text/csv"
            )

        except Exception as e:
            st.error(f"Prediction error: {e}")
    
# -----------------------------------------
# HISTORY PAGE
# -----------------------------------------

elif page == "History":

    st.title("📜 Prediction History")

    try:
        history_df = get_company_predictions()

        if history_df.empty:
            st.info("No prediction history found.")

        else:
            st.success(
                f"Total saved records: {len(history_df)}"
            )

            st.dataframe(
                history_df,
                use_container_width=True
            )

            history_csv = history_df.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="⬇️ Download History",
                data=history_csv,
                file_name="prediction_history.csv",
                mime="text/csv"
            )

    except Exception as e:
        st.error(f"History error: {e}")


# -----------------------------------------
# FOOTER
# -----------------------------------------

st.divider()

st.caption(
    "AI-Powered Customer Churn Prediction | "
    "Final Year Project"
)



                            


 
