
import streamlit as st
import mysql.connector
import pandas as pd
from datetime import date, datetime, timedelta

# Database connection
def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Prettyesther2.",  # 🔐 Use env variable in production
        database="evolve_fitness"
    )

# ---------------------- PAGE: Home Overview ----------------------
def home_page():
    st.title("Evolve Fitness Overview")

    conn = connect_db()
    cursor = conn.cursor()

    # Count queries
    cursor.execute("SELECT COUNT(*) FROM members")
    total_members = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM instructors")
    total_instructors = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM classes")
    total_classes = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM payments")
    total_payments = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM bookings")
    total_bookings = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM membership_tiers")
    total_tiers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM class_sessions")
    total_sessions = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    # Show KPIs as metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Members", total_members)
    col2.metric("Instructors", total_instructors)
    col3.metric("Classes", total_classes)

    col4, col5, col6 = st.columns(3)
    col4.metric("Payments", total_payments)
    col5.metric("Bookings", total_bookings)
    col6.metric("Membership Tiers", total_tiers)

    st.metric("Class Sessions", total_sessions)


import pandas as pd
import altair as alt
import streamlit as st

def analytics_page():
    st.title("📊 Analytics Dashboard")

    conn = connect_db()
    cursor = conn.cursor()

    # Monthly New Members
    cursor.execute("""
        SELECT DATE_FORMAT(RegistrationDate, '%Y-%m') AS Month, COUNT(*) AS NewMembers 
        FROM members 
        GROUP BY Month
        ORDER BY Month;
    """)
    new_members_data = cursor.fetchall()

    if new_members_data:
        df_new_members = pd.DataFrame(new_members_data, columns=['Month', 'NewMembers'])
        df_new_members['Month'] = pd.to_datetime(df_new_members['Month'])
        st.subheader("Monthly New Members")
        st.line_chart(df_new_members.set_index('Month')['NewMembers'])
    else:
        st.info("No membership registration data available yet.")

    # Bookings Over Time
    cursor.execute("""
        SELECT DATE_FORMAT(BookingTimestamp, '%Y-%m') AS Month, COUNT(*) AS BookingCount
        FROM bookings
        GROUP BY Month
        ORDER BY Month;
""")


    bookings_data = cursor.fetchall()

    if bookings_data:
        df_bookings = pd.DataFrame(bookings_data, columns=['Month', 'BookingCount'])
        df_bookings['Month'] = pd.to_datetime(df_bookings['Month'])
        st.subheader("Bookings Over Time")
        st.line_chart(df_bookings.set_index('Month')['BookingCount'])
    else:
        st.info("No booking data available yet.")

    # Revenue Over Time
    
    cursor.execute("""
    SELECT 
        DATE_FORMAT(PaymentDate, '%Y-%m') AS Month, 
        SUM(AmountPaid) AS Revenue
    FROM payments
    WHERE PaymentStatus = 'Paid'
    GROUP BY Month
    ORDER BY Month;
""")

    revenue_data = cursor.fetchall()

    if revenue_data:
        df_revenue = pd.DataFrame(revenue_data, columns=['Month', 'TotalRevenue'])
        df_revenue['Month'] = pd.to_datetime(df_revenue['Month'])
        st.subheader("Revenue Over Time")
        st.line_chart(df_revenue.set_index('Month')['TotalRevenue'])
    else:
        st.info("No payment data available yet.")

    # Active vs Inactive Members
    cursor.execute("""
        SELECT 
            CASE 
                WHEN membership_status = 'Active' THEN 'Active'
                ELSE 'Inactive'
            END AS StatusCategory, 
            COUNT(*) AS Count
        FROM members
        GROUP BY StatusCategory;
    """)
    status_data = cursor.fetchall()

    if status_data:
        df_status = pd.DataFrame(status_data, columns=['StatusCategory', 'Count'])
        st.subheader("Active vs Inactive Members")
        chart = alt.Chart(df_status).mark_bar().encode(
            x='StatusCategory',
            y='Count',
            color='StatusCategory'
        ).properties(width=600)
        st.altair_chart(chart, use_container_width=True)
    else:
        st.info("No membership status data available.")

    cursor.close()
    conn.close()





# ---------------------- PAGE: View Members ----------------------
def view_members_page():
    st.title("All Registered Members")

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    query = """
    SELECT 
        m.MemberID,
        m.FirstName,
        m.LastName,
        m.Email,
        m.Phone,
        m.membership_status,
        m.RegistrationDate,
        mt.TierName AS MembershipTier
    FROM 
        members m
    LEFT JOIN 
        membership_tiers mt ON m.TierID = mt.TierID
    WHERE 
        m.membership_status != 'Deleted'
    ORDER BY 
        m.FirstName, m.LastName
    """
    cursor.execute(query)
    data = cursor.fetchall()
    df = pd.DataFrame(data)

    st.dataframe(df)

    cursor.close()
    conn.close()

# ---------------------- PAGE: Search Members ----------------------
def search_members_page():
    st.title("Search Members")

    # Connect to DB
    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    # Get membership tiers for dropdown
    cursor.execute("SELECT TierID, TierName FROM membership_tiers")
    tiers = cursor.fetchall()
    tier_options = ["All"] + [tier["TierName"] for tier in tiers]

    # User inputs
    name_search = st.text_input("Search by Name")
    selected_tier = st.selectbox("Filter by Membership Tier", tier_options)

    # Build SQL query dynamically
    query = """
        SELECT m.MemberID, m.FirstName, m.LastName, m.membership_status, mt.TierName
        FROM members m
        LEFT JOIN membership_tiers mt ON m.TierID = mt.TierID
        WHERE 1=1
        AND m.membership_status != 'Deleted'
    """
    params = []

    # Filter by name if entered
    if name_search:
        query += " AND (m.FirstName LIKE %s OR m.LastName LIKE %s)"
        like_pattern = f"%{name_search}%"
        params.extend([like_pattern, like_pattern])

    # Filter by tier if not "All"
    if selected_tier != "All":
        query += " AND mt.TierName = %s"
        params.append(selected_tier)

    cursor.execute(query, params)
    data = cursor.fetchall()
    df = pd.DataFrame(data)

    if df.empty:
        st.info("No members found for your search criteria.")
    else:
        st.dataframe(df)

    cursor.close()
    conn.close()

# ---------------------- Get Membership Tiers ----------------------
def get_membership_tiers():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT TierID, TierName FROM membership_tiers ORDER BY TierName")
    tiers = cursor.fetchall()
    cursor.close()
    conn.close()
    return tiers  # list of tuples [(TierID, TierName), ...]

# ---------------------- PAGE: Registration ----------------------

def registration_page():
    st.title("Register New Member")

    tiers = get_membership_tiers()
    tier_dict = {name: tid for tid, name in tiers}

    if "registration_success" in st.session_state:
        st.success(st.session_state["registration_success"])
        del st.session_state["registration_success"]  # Clear message after displaying
        return  # Optional: stop further rendering of the form

    with st.form("registration_form"):
        first_name = st.text_input("First Name", max_chars=50)
        last_name = st.text_input("Last Name", max_chars=50)
        dob = st.date_input(
            "Date of Birth",
            min_value=date(1900, 1, 1),
            max_value=date.today(),
            value=date(2000, 1, 1)
        )
        email = st.text_input("Email")
        phone = st.text_input("Phone Number")
        tier_name = st.selectbox("Membership Tier", options=list(tier_dict.keys()))

        submitted = st.form_submit_button("Register Member")

        if submitted:
            if not first_name or not last_name or not email or not phone:
                st.error("Please fill in all required fields.")
            else:
                registration_date = datetime.today().strftime("%Y-%m-%d")
                last_payment_date = registration_date
                next_payment_due_date = (datetime.today() + timedelta(days=30)).strftime("%Y-%m-%d")
                join_date = registration_date
                expiry_date = (datetime.today() + timedelta(days=365)).strftime("%Y-%m-%d")

                try:
                    conn = connect_db()
                    cursor = conn.cursor()

                    insert_query = """
                    INSERT INTO members 
                    (FirstName, LastName, DOB, Email, Phone, RegistrationDate, membership_status, TierID, LastPaymentDate, NextPaymentDueDate, JoinDate, ExpiryDate)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """

                    cursor.execute(insert_query, (
                        first_name,
                        last_name,
                        dob.strftime("%Y-%m-%d"),
                        email,
                        phone,
                        registration_date,
                        'Active',
                        tier_dict[tier_name],
                        last_payment_date,
                        next_payment_due_date,
                        join_date,
                        expiry_date
                    ))

                    conn.commit()
                    cursor.close()
                    conn.close()

                    # Set session state flag and rerun
                    st.session_state["registration_success"] = f"Member {first_name} {last_name} registered successfully!"
                    st.rerun()

                except mysql.connector.Error as err:
                    st.error(f"Database error: {err}")


def update_member_page():
    st.title("Update Member Information")

    conn = connect_db()
    cursor = conn.cursor(dictionary=True)

    # Fetch members for dropdown (you can use email or full name)
    cursor.execute("SELECT MemberID, CONCAT(FirstName, ' ', LastName, ' - ', Email) AS display_name FROM members WHERE membership_status != 'Deleted' ORDER BY FirstName")
    members = cursor.fetchall()

    member_options = {m['display_name']: m['MemberID'] for m in members}
    selected_member_display = st.selectbox("Select a member to edit", options=["-- Select --"] + list(member_options.keys()))

    if selected_member_display != "-- Select --":
        member_id = member_options[selected_member_display]

        # Fetch member details
        cursor.execute("SELECT * FROM members WHERE MemberID = %s", (member_id,))
        member = cursor.fetchone()

        if member:
            tiers = get_membership_tiers()
            tier_dict = {name: tid for tid, name in tiers}
            reverse_tier_dict = {tid: name for tid, name in tiers}

            with st.form("update_form"):
                first_name = st.text_input("First Name", value=member['FirstName'])
                last_name = st.text_input("Last Name", value=member['LastName'])
                dob = st.date_input("Date of Birth", value=member['DOB'] if member['DOB'] else date(2000, 1, 1),
                                    min_value=date(1900, 1, 1), max_value=date.today())
                email = st.text_input("Email", value=member['Email'])
                phone = st.text_input("Phone Number", value=member['Phone'])
                tier_name = st.selectbox("Membership Tier", options=list(tier_dict.keys()),
                                        index=list(tier_dict.values()).index(member['TierID']) if member['TierID'] in tier_dict.values() else 0)
                membership_status = st.selectbox("Membership Status", ['Active', 'Expired', 'Suspended'], 
                                                 index=['Active', 'Expired', 'Suspended'].index(member['membership_status']))

                submitted = st.form_submit_button("Update Member")

                if submitted:
                    if not first_name or not last_name or not email or not phone:
                        st.error("Please fill in all required fields.")
                    else:
                        try:
                            update_query = """
                            UPDATE members SET FirstName=%s, LastName=%s, DOB=%s, Email=%s, Phone=%s, 
                            membership_status=%s, TierID=%s
                            WHERE MemberID=%s
                            """
                            cursor.execute(update_query, (
                                first_name,
                                last_name,
                                dob.strftime("%Y-%m-%d"),
                                email,
                                phone,
                                membership_status,
                                tier_dict[tier_name],
                                member_id
                            ))
                            conn.commit()
                            st.success(f"Member {first_name} {last_name} updated successfully!")
                            st.rerun()  # Clears form by rerunning the app

                        except mysql.connector.Error as err:
                            st.error(f"Database error: {err}")

    cursor.close()
    conn.close()


def delete_member_page():
    st.title("Delete Member")
    st.markdown("### Select a member to mark as deleted")

    try:
        conn = connect_db()
        cursor = conn.cursor()

        # Only fetch active members (excluding 'Deleted')
        cursor.execute("SELECT MemberID, FirstName, LastName, Email FROM members WHERE membership_status != 'Deleted' ORDER BY FirstName")
        members = cursor.fetchall()

        if members:
            member_dict = {
                f"{first} {last} - {email} (ID: {member_id})": member_id
                for member_id, first, last, email in members
            }

            selected_member_display = st.selectbox("Choose Member", list(member_dict.keys()))

            confirm = st.checkbox("I confirm I want to mark this member as deleted.")
            if confirm and st.button("🗑️ Soft Delete Member"):
                member_id = member_dict[selected_member_display]
                try:
                    cursor.execute("UPDATE members SET membership_status = 'Deleted' WHERE MemberID = %s", (member_id,))
                    conn.commit()
                    st.success(f"Member '{selected_member_display}' marked as deleted.")
                    st.rerun()
                except mysql.connector.Error as err:
                    st.error(f"Database error: {err}")
        else:
            st.info("No active members to delete.")

    except mysql.connector.Error as conn_err:
        st.error(f"Connection error: {conn_err}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

# adding renewal and expiry date
def renewals_and_expiry_page():
    st.title("Renewals & Expiry")

    try:
        conn = connect_db()
        cursor = conn.cursor(dictionary=True)

        today = datetime.today().date()
        next_30_days = today + timedelta(days=30)

        # Members expiring within 30 days
        cursor.execute("""
            SELECT MemberID, FirstName, LastName, Email, Phone, ExpiryDate 
            FROM members
            WHERE ExpiryDate BETWEEN %s AND %s
            ORDER BY ExpiryDate ASC
        """, (today, next_30_days))
        expiring_soon = cursor.fetchall()

        # Members already expired
        cursor.execute("""
            SELECT MemberID, FirstName, LastName, Email, Phone, ExpiryDate 
            FROM members
            WHERE ExpiryDate < %s
            ORDER BY ExpiryDate ASC
        """, (today,))
        overdue_members = cursor.fetchall()

        # Display expiring soon
        st.subheader("📅 Members Expiring Within 30 Days")
        if expiring_soon:
            st.table(expiring_soon)
        else:
            st.info("No members expiring within the next 30 days.")

        # Display overdue
        st.subheader("⚠️ Overdue Memberships")
        if overdue_members:
            st.table(overdue_members)
        else:
            st.info("No overdue memberships.")

        cursor.close()
        conn.close()

    except mysql.connector.Error as err:
        st.error(f"Database error: {err}")



# ---------------------- Main App ----------------------
def main():
    st.set_page_config(page_title="Evolve Fitness App", layout="wide")

    st.sidebar.title("Navigation")
    page = st.sidebar.radio("Go to", ["🏠 Overview", "👥 View Members", "🔍 Search Members", "➕ Register Member", "✏️ Update Member", "🗑️ Delete Member", "Analytics", "Renewals & Expiry"])


    if page == "🏠 Overview":
        home_page()
    elif page == "👥 View Members":
        view_members_page()
    elif page == "🔍 Search Members":
        search_members_page()
    elif page == "➕ Register Member":
        registration_page()
    elif page == "✏️ Update Member":
        update_member_page()
    elif page == "🗑️ Delete Member":
        delete_member_page()
    elif page == "Analytics":
        analytics_page()
    if page == "Renewals & Expiry":
        renewals_and_expiry_page()



if __name__ == "__main__":
    main()


