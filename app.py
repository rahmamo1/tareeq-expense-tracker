import streamlit as st
import pandas as pd

from decimal import Decimal

from src.ai_service import extract_expenses, AIServiceError

from src.expense_service import (
    validate_extraction,
    build_clarification_context,
    ClarificationRequired,
    ExpenseValidationError,
)

from src.database import (
    save_expenses,
    get_all_expenses,
    DatabaseError,
)

from src.schemas import SourceType


# --------------------------------------------------
# 1. Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Tareeq Expense Tracker",
    page_icon="💰",
    layout="wide",
)

st.title("💰 Tareeq Expense Tracker")
st.caption("AI-powered expense tracking for field technicians")


# --------------------------------------------------
# 2. Session State Initialization
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_submission" not in st.session_state:
    st.session_state.pending_submission = None


# --------------------------------------------------
# 3. Sidebar Navigation
# --------------------------------------------------

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose a page:",
    ["Expense Chat", "Expenses Dashboard"],
)

technician_name = st.sidebar.text_input(
    "Technician Name",
    placeholder="Enter your name",
)


# --------------------------------------------------
# 4. Helper Functions
# --------------------------------------------------

def add_message(role: str, content: str):
    """Add a message to the chat history."""

    st.session_state.messages.append(
        {
            "role": role,
            "content": content,
        }
    )


def process_extraction(
    message: str,
    image_bytes: bytes | None,
    image_mime_type: str | None,
    technician: str,
    source_type: SourceType,
):
    """
    Extract, validate, and save expenses.

    Expenses are saved only when all extracted
    expenses are confirmed and valid.
    """

    try:
        # Step 1: Extract expenses using Gemini
        result = extract_expenses(
            message=message,
            image_bytes=image_bytes,
            image_mime_type=image_mime_type,
        )

        # Step 2: Check if clarification is required
        if result.needs_clarification:

            st.session_state.pending_submission = {
                "original_message": message,
                "image_bytes": image_bytes,
                "image_mime_type": image_mime_type,
                "clarification_question": (
                    result.clarification_question
                ),
                "source_type": source_type,
            }

            add_message(
                "assistant",
                result.clarification_question
                or "Please clarify the expense details.",
            )

            return

        # Step 3: Validate extracted expenses
        expenses = validate_extraction(result)

        # Step 4: Save confirmed expenses
        saved_ids = save_expenses(
            expenses=expenses,
            technician_name=technician or None,
            source_type=source_type,
        )

        st.session_state.pending_submission = None

        add_message(
            "assistant",
            f"✅ Successfully saved {len(saved_ids)} expense(s).",
        )

    except ClarificationRequired as e:

        add_message(
            "assistant",
            f"❓ Clarification required: {e}",
        )

    except ExpenseValidationError as e:

        add_message(
            "assistant",
            f"⚠️ Expense validation failed: {e}",
        )

    except AIServiceError as e:

        print(f"AI Service Error: {e}")

        add_message(
            "assistant",
            "❌ Sorry, we couldn't process your expense. "
            "Please try again in a moment. "
            "If the problem continues, contact support.",
        )

    except DatabaseError as e:

        print(f"Database Error: {e}")

        add_message(
            "assistant",
            "❌ We couldn't save your expense. "
            "Your expense was not confirmed as saved. "
            "Please try again later.",
        )

    except ValueError as e:

        add_message(
            "assistant",
            f"⚠️ Invalid input: {e}",
        )


# --------------------------------------------------
# 5. Expense Chat Page
# --------------------------------------------------

if page == "Expense Chat":

    st.header("💬 Expense Chat")

    st.write(
        "Send an expense message or upload a receipt image."
    )

    # Display previous messages
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.write(message["content"])

    # Show clarification form when needed
    if st.session_state.pending_submission is not None:

        st.info(
            "The previous expense needs clarification "
            "before it can be saved."
        )

        pending = st.session_state.pending_submission

        with st.form("clarification_form"):

            st.write(
                pending["clarification_question"]
            )

            clarification_reply = st.text_input(
                "Your clarification:",
                placeholder="Enter the missing information...",
            )

            clarification_submitted = st.form_submit_button(
                "Submit Clarification"
            )

        if clarification_submitted:

            if not clarification_reply.strip():

                st.warning(
                    "Please enter your clarification first."
                )

            else:

                add_message(
                    "user",
                    clarification_reply.strip(),
                )

                clarification_context = (
                    build_clarification_context(
                        original_message=pending[
                            "original_message"
                        ],
                        clarification_question=pending[
                            "clarification_question"
                        ],
                        user_reply=clarification_reply,
                    )
                )

                process_extraction(
                    message=clarification_context,
                    image_bytes=pending["image_bytes"],
                    image_mime_type=pending["image_mime_type"],
                    technician=technician_name,
                    source_type=pending["source_type"],
                )

                st.rerun()

    else:

        # New expense submission
        with st.form("expense_form"):

            message = st.text_area(
                "Expense details",
                placeholder=(
                    "Example: I paid 250 EGP for fuel today."
                ),
            )

            uploaded_image = st.file_uploader(
                "Attach a receipt image (optional)",
                type=[
                    "jpg",
                    "jpeg",
                    "png",
                    "webp",
                    "heic",
                    "heif",
                    "bmp",
                    "gif",
                ],
            )

            submitted = st.form_submit_button(
                "Send Expense"
            )

        if submitted:

            image_bytes = (
                uploaded_image.getvalue()
                if uploaded_image is not None
                else None
            )

            image_mime_type = (
                uploaded_image.type
                if uploaded_image is not None
                else None
            )

            if not message.strip() and image_bytes is None:

                st.warning(
                    "Please enter an expense message "
                    "or upload a receipt image."
                )

            else:

                add_message(
                    "user",
                    message.strip()
                    if message.strip()
                    else "📎 Receipt image submitted.",
                )

                source_type = (
                    SourceType.IMAGE
                    if image_bytes is not None
                    else SourceType.TEXT
                )

                process_extraction(
                    message=message,
                    image_bytes=image_bytes,
                    image_mime_type=image_mime_type,
                    technician=technician_name,
                    source_type=source_type,
                )

                st.rerun()


# --------------------------------------------------
# 6. Expenses Dashboard Page
# --------------------------------------------------

elif page == "Expenses Dashboard":

    st.header("📊 Expenses Dashboard")
    st.caption("Monitor and analyze technician expenses.")

    try:
        records = get_all_expenses()

        if not records:
            st.info("No expenses have been saved yet.")

        else:
            # 1. Convert records to DataFrame
            df = pd.DataFrame([
                record.model_dump()
                for record in records
            ])

            df["amount"] = df["amount"].apply(float)

            df["expense_date"] = pd.to_datetime(
                df["expense_date"],
                errors="coerce"
            )

            # 2. Filters
            st.subheader("Filters")

            col1, col2, col3 = st.columns(3)

            with col1:
                technicians = sorted(
                    df["technician_name"]
                    .dropna()
                    .unique()
                    .tolist()
                )

                selected_technician = st.selectbox(
                    "Technician",
                    ["All Technicians"] + technicians,
                )

            with col2:
                currencies = sorted(
                    df["currency"].unique().tolist()
                )

                selected_currency = st.selectbox(
                    "Currency",
                    ["All Currencies"] + currencies,
                )

            with col3:
                categories = sorted(
                    df["category"].unique().tolist()
                )

                selected_category = st.selectbox(
                    "Category",
                    ["All Categories"] + categories,
                )

            # 3. Apply filters
            filtered_df = df.copy()

            if selected_technician != "All Technicians":
                filtered_df = filtered_df[
                    filtered_df["technician_name"]
                    == selected_technician
                ]

            if selected_currency != "All Currencies":
                filtered_df = filtered_df[
                    filtered_df["currency"]
                    == selected_currency
                ]

            if selected_category != "All Categories":
                filtered_df = filtered_df[
                    filtered_df["category"]
                    == selected_category
                ]

            # 4. Date filter
            st.subheader("Date Range")

            valid_dates = filtered_df[
                "expense_date"
            ].dropna()

            if not valid_dates.empty:

                min_date = valid_dates.min().date()
                max_date = valid_dates.max().date()

                date_range = st.date_input(
                    "Select expense date range",
                    value=(min_date, max_date),
                    min_value=min_date,
                    max_value=max_date,
                )

                if len(date_range) == 2:
                    start_date, end_date = date_range

                    filtered_df = filtered_df[
                        filtered_df["expense_date"].isna()
                        | (
                            (filtered_df["expense_date"].dt.date >= start_date)
                            & (filtered_df["expense_date"].dt.date <= end_date)
                        )
                    ]

            # 5. Summary metrics
            st.divider()
            st.subheader("Expense Summary")

            total_expenses = len(filtered_df)

            total_amount = filtered_df.groupby(
                "currency"
            )["amount"].sum()

            average_amount = filtered_df.groupby(
                "currency"
            )["amount"].mean()

            col1, col2 = st.columns(2)

            col1.metric(
                "Number of Expenses",
                total_expenses,
            )

            col2.metric(
                "Number of Technicians",
                filtered_df["technician_name"].nunique(),
            )

            st.write("**Total Amount by Currency**")

            if total_amount.empty:
                st.info("No matching expenses.")

            else:
                for currency, amount in total_amount.items():
                    st.metric(
                        f"Total ({currency})",
                        f"{amount:,.2f} {currency}",
                    )

            st.write("**Average Expense by Currency**")

            for currency, amount in average_amount.items():
                st.write(
                    f"- {currency}: {amount:,.2f}"
                )

            # 6. Charts
            st.divider()
            st.subheader("Expense Analysis")

            if not filtered_df.empty:

                chart_col1, chart_col2 = st.columns(2)

                with chart_col1:
                    st.write("Expenses by Category")

                    category_totals = (
                        filtered_df.groupby(
                            "category"
                        )["amount"]
                        .sum()
                        .sort_values(ascending=False)
                    )

                    st.bar_chart(category_totals)

                with chart_col2:
                    st.write("Expenses by Technician")

                    technician_totals = (
                        filtered_df.dropna(
                            subset=["technician_name"]
                        )
                        .groupby("technician_name")["amount"]
                        .sum()
                    )

                    st.bar_chart(technician_totals)

            else:
                st.info("No expenses match the selected filters.")

            # 7. Expenses table
            st.divider()
            st.subheader("Expense Records")

            display_columns = [
                "id",
                "technician_name",
                "amount",
                "currency",
                "category",
                "description",
                "expense_date",
                "merchant",
                "source_type",
                "created_at",
            ]

            st.dataframe(
                filtered_df[display_columns],
                width="stretch",
                hide_index=True,
            )

    except DatabaseError as e:
        st.error(f"Could not load expenses: {e}")