# combined_app.py - FIXED VERSION WITH DEBUG

import streamlit as st
import time
from search_logic import JobSearchEngine
from cv_extractor import extract_text_from_pdf, parse_cv_with_gemini
from rag_logic import generate_explanation
import google.generativeai as genai
from user_storage2 import register_user, verify_login, save_user_data, load_user_data, check_profile_exists 
import plotly.express as px
import pandas as pd
from datetime import datetime

# --- CONFIGURATION ---
st.set_page_config(page_title="JobFlow", layout="wide", initial_sidebar_state="expanded")

# --- SESSION STATE INITIALIZATION ---
if 'page' not in st.session_state:
    st.session_state['page'] = 1
if 'username' not in st.session_state:
    st.session_state['username'] = "Guest"
if 'user_profile' not in st.session_state:
    st.session_state['user_profile'] = {}
if 'chat_history' not in st.session_state:
    st.session_state['chat_history'] = {} 
if 'matches' not in st.session_state:
    st.session_state['matches'] = []
if 'f_loc' not in st.session_state:
    st.session_state['f_loc'] = 'All Locations'
if 'f_type' not in st.session_state:
    st.session_state['f_type'] = []
if 'f_sal_min' not in st.session_state:
    st.session_state['f_sal_min'] = 0
if 'f_sal_max' not in st.session_state:
    st.session_state['f_sal_max'] = 0
if 'search_page_num' not in st.session_state:
    st.session_state['search_page_num'] = 0 
if 'applied_jobs' not in st.session_state:
    st.session_state['applied_jobs'] = [] 


@st.cache_resource
def load_engine():
    return JobSearchEngine()

engine = load_engine()

# FIX: Enhanced save function with detailed error reporting
def save_current_state():
    """Bundles and saves all persistent data with validation."""
    username_key = st.session_state.get('username', 'Guest')
    
    # DEBUG: Print what we're trying to save
    print(f"\n=== SAVE ATTEMPT ===")
    print(f"Username: {username_key}")
    print(f"Is Guest?: {username_key == 'Guest'}")
    print(f"Profile keys: {list(st.session_state.get('user_profile', {}).keys())}")
    print(f"Applied jobs count: {len(st.session_state.get('applied_jobs', []))}")
    
    if username_key == "Guest" or not username_key:
        print("SAVE BLOCKED: Guest mode or no username")
        return False
    
    filters_to_save = {
        "location": st.session_state.get('f_loc', 'All Locations'),
        "type": st.session_state.get('f_type', []),
        "salary_min": st.session_state.get('f_sal_min', 0),
        "salary_max": st.session_state.get('f_sal_max', 0)
    }
    
    success = save_user_data(
        username_key,
        st.session_state.get('user_profile', {}),
        st.session_state.get('matches', []), 
        st.session_state.get('chat_history', {}),
        filters_to_save,
        st.session_state.get('applied_jobs', [])
    )
    
    print(f"SAVE RESULT: {success}")
    print("=" * 50)
    
    return success

def go_to_page(page_num):
    st.session_state['page'] = page_num
    st.rerun()

def logout():
    """Clear all session state and return to landing page."""
    # Save before logging out
    save_current_state()
    
    # Clear all session state
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    
    # Reinitialize with defaults
    st.session_state['page'] = 1
    st.session_state['username'] = "Guest"
    st.session_state['user_profile'] = {}
    st.session_state['chat_history'] = {}
    st.session_state['matches'] = []
    st.session_state['f_loc'] = 'All Locations'
    st.session_state['f_type'] = []
    st.session_state['f_sal_min'] = 0
    st.session_state['f_sal_max'] = 0
    st.session_state['search_page_num'] = 0
    st.session_state['applied_jobs'] = []
    
    st.rerun()

def is_complete_profile(profile_data):
    """Check if profile has essential data."""
    if not profile_data:
        return False
    
    has_name = bool(profile_data.get('name'))
    has_role = bool(profile_data.get('current_role'))
    has_skills = bool(profile_data.get('skills'))
    has_summary = bool(profile_data.get('summarized_profile'))
    
    return has_name and (has_role or has_skills or has_summary)

# --- LOGIN PAGE (Page 101) ---
def show_page_1L():
    st.title("🔐 JobFlow Login")
    
    with st.container(border=True):
        st.subheader("Log in to your account")
        with st.form("login_form"):
            login_email = st.text_input("Email", key="login_email_input")
            login_password = st.text_input("Password", type="password", key="login_password_input")
            login_submitted = st.form_submit_button("Log In", type="primary")

            if login_submitted:
                success, result = verify_login(login_email, login_password)
                if success:
                    username_key = result 
                    st.session_state['username'] = username_key 
                    
                    # DEBUG
                    print(f"\n=== LOGIN SUCCESS ===")
                    print(f"Username set to: {st.session_state['username']}")
                    
                    all_data = load_user_data(username_key)
                    
                    if all_data is None:
                        st.warning("Welcome! Please create your profile now.")
                        st.session_state['user_profile'] = {}
                        st.session_state['matches'] = []
                        st.session_state['chat_history'] = {}
                        st.session_state['applied_jobs'] = []
                        time.sleep(1)
                        go_to_page(10)
                        return
                    
                    profile_data = all_data.get('user_profile', {})
                    
                    if is_complete_profile(profile_data):
                        st.session_state['user_profile'] = profile_data
                        st.session_state['matches'] = all_data.get('job_matches', [])
                        st.session_state['chat_history'] = all_data.get('chat_history', {})
                        st.session_state['applied_jobs'] = all_data.get('applied_jobs', [])
                        
                        filters = all_data.get('search_filters', {})
                        st.session_state['f_loc'] = filters.get('location', 'All Locations')
                        st.session_state['f_type'] = filters.get('type', [])
                        st.session_state['f_sal_min'] = filters.get('salary_min', 0)
                        st.session_state['f_sal_max'] = filters.get('salary_max', 0)
                        
                        # DEBUG
                        print(f"Loaded profile: {profile_data.get('name')}")
                        print(f"Loaded applied jobs: {len(st.session_state['applied_jobs'])}")
                        
                        st.success(f"Login successful. Welcome back, {username_key}!")
                        time.sleep(1)
                        go_to_page(4)
                    else:
                        st.warning("Login successful, but your profile is incomplete. Please complete it now.")
                        st.session_state['user_profile'] = profile_data
                        time.sleep(1)
                        go_to_page(10)
                else:
                    st.error(f"Login failed: {result}")
    
    if st.button("← Back to Start"):
        go_to_page(1)

# --- REGISTRATION PAGE (Page 102) ---
def show_page_1R():
    st.title("✏️ JobFlow Registration")

    with st.container(border=True):
        st.subheader("Create a new account")
        with st.form("register_form"):
            reg_email = st.text_input("Email (Required)", key="reg_email_input")
            reg_password = st.text_input("Password (min 5 characters)", type="password", key="reg_password_input")
            reg_username_key = st.text_input("Your Name (Used for Profile Key)", key="reg_username_key_input") 
            
            register_submitted = st.form_submit_button("Register Account", type="primary")

            if register_submitted:
                if not reg_username_key:
                    st.error("Your Name is required.")
                else:
                    success, message = register_user(reg_email, reg_password, reg_username_key)
                    if success:
                        st.success(f"Registration successful for {reg_email}! Please create your profile.")
                        st.session_state['username'] = reg_username_key
                        st.session_state['user_profile'] = {}
                        
                        # DEBUG
                        print(f"\n=== REGISTRATION ===")
                        print(f"Set username to: {st.session_state['username']}")
                        
                        time.sleep(1)
                        go_to_page(10)
                    else:
                        st.error(f"Registration failed: {message}")
                        
    if st.button("← Back to Start"):
        go_to_page(1)

# PAGE 1: LANDING
def show_page_1():
    st.title("JobFlow")
    st.markdown("### Let's get you hired.")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info("🔐 **Existing User?**")
        if st.button("Log In", use_container_width=True):
            go_to_page(101)

    with col2:
        st.info("✏️ **New User?**")
        if st.button("Register", use_container_width=True):
            go_to_page(102)

    with col3:
        st.info("👤 **Guest Mode**")
        if st.button("Continue as Guest", use_container_width=True):
            st.session_state['username'] = "Guest"
            st.session_state['user_profile'] = {}
            st.warning("Progress will NOT be saved.")
            time.sleep(1)
            go_to_page(10)

# PAGE 10: Profile Creation Entry Point
def show_page_10():
    st.title(f"Welcome, {st.session_state['username']}! 👋")
    st.markdown("### Finish setting up your professional profile.")
    st.info("Please upload your CV or enter your details.")
    
    # DEBUG DISPLAY
    with st.expander("🔍 DEBUG INFO", expanded=False):
        st.write(f"**Current Username:** `{st.session_state.get('username', 'NOT SET')}`")
        st.write(f"**Is Guest?:** {st.session_state.get('username') == 'Guest'}")
        st.write(f"**Profile Keys:** {list(st.session_state.get('user_profile', {}).keys())}")
    
    col1, col2 = st.columns(2)
    with col1:
        st.info("📄 **Upload CV (Recommended)**")
        uploaded_file = st.file_uploader("Upload PDF Resume", type=["pdf"], key="cv_upload_p10")
        if uploaded_file:
            with st.spinner("Analyzing your CV..."):
                with open("temp_cv.pdf", "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                raw_text = extract_text_from_pdf("temp_cv.pdf")
                profile = parse_cv_with_gemini(raw_text)
                
                st.session_state['user_profile'] = profile
                st.success("CV Parsed!")
                time.sleep(1)
                go_to_page(3)
    with col2:
        st.info("✏️ **Input Manually**")
        if st.button("Start Manual Input", key="manual_input_p10"):
            go_to_page(2)

# PAGE 2: MANUAL INPUT
def show_page_2():
    st.title("✏️ Tell us about yourself")
    
    default_name = st.session_state['user_profile'].get('name', st.session_state.get('username', ''))
    if default_name == "Guest": 
        default_name = "" 
    
    with st.form("manual_input_form"):
        name = st.text_input("Full Name", value=default_name)
        role = st.text_input("Current Role", value=st.session_state['user_profile'].get('current_role', ''))
        exp = st.number_input("Years of Experience", min_value=0, value=st.session_state['user_profile'].get('years_experience', 0))
        
        current_skills = ", ".join(st.session_state['user_profile'].get('skills', []))
        skills_str = st.text_area("Skills (comma separated)", value=current_skills)
        
        summary = st.text_area("Professional Summary", value=st.session_state['user_profile'].get('summarized_profile', ''))
        
        if st.form_submit_button("Save & Review"):
            st.session_state['user_profile'] = {
                "name": name,
                "current_role": role,
                "years_experience": int(exp),
                "skills": [s.strip() for s in skills_str.split(',') if s.strip()],
                "summarized_profile": summary
            }
            go_to_page(3)

    # Only show back button if user is not logged in (i.e., in initial setup)
    if st.session_state.get('username') == "Guest" or not is_complete_profile(st.session_state.get('user_profile', {})):
        if st.button("← Back"):
            go_to_page(1)

# PAGE 3: REVIEW & SAVE
def show_page_3():
    st.title("📋 Review Your Profile")
    st.caption("This is what our AI understood. Is this correct?")
    
    profile = st.session_state['user_profile']
    
    # DEBUG DISPLAY
    with st.expander("🔍 DEBUG INFO", expanded=False):
        st.write(f"**Current Username:** `{st.session_state.get('username', 'NOT SET')}`")
        st.write(f"**Is Guest?:** {st.session_state.get('username') == 'Guest'}")
        st.json(profile)
    
    with st.container(border=True):
        col1, col2 = st.columns([1, 3])
        with col1:
            st.metric("Experience", f"{profile.get('years_experience', 0)} Years")
        with col2:
            st.subheader(profile.get('name', 'User'))
            st.write(f"**Role:** {profile.get('current_role', 'N/A')}")
        
        st.divider()
        st.markdown("**Skills Identified:**")
        st.markdown(f"_{', '.join(profile.get('skills', []))}_")
        
        st.divider()
        st.markdown("**Summary:**")
        st.info(profile.get('summarized_profile', 'N/A'))

    col_edit, col_submit = st.columns(2)
    with col_edit:
        if st.button("✏️ Edit Data"):
            go_to_page(2)
    with col_submit:
        if st.button("✅ Looks Good! Go to Dashboard", type="primary"):
            if not is_complete_profile(st.session_state['user_profile']):
                st.error("Profile is incomplete. Please fill in at least your name and one other field.")
                return
            
            with st.spinner("Saving your profile..."):
                success = save_current_state()
            
            if success:
                st.success(f"✅ Profile saved successfully for {st.session_state['username']}!")
                time.sleep(1.5)
                go_to_page(4)
            else:
                st.error(f"❌ Failed to save profile. Username: {st.session_state.get('username', 'NOT SET')}")
                st.info("Check the terminal/console for detailed error logs.")

# PAGE 4: DASHBOARD
def show_dashboard():
    # Header with logout button
    col_title, col_logout = st.columns([5, 1])
    with col_title:
        st.title("📊 My Career Dashboard")
        st.markdown(f"Welcome back, **{st.session_state.get('username', 'User')}**!")
    with col_logout:
        st.write("")  # Spacing
        if st.button("🚪 Logout", type="secondary", use_container_width=True):
            logout()
    
    profile = st.session_state.get('user_profile', {})
    
    # DEBUG DISPLAY
    with st.expander("🔍 DEBUG INFO", expanded=False):
        st.write(f"**Current Username:** `{st.session_state.get('username', 'NOT SET')}`")
        st.write(f"**Applied Jobs Count:** {len(st.session_state.get('applied_jobs', []))}")
        if st.button("Test Save Now"):
            result = save_current_state()
            st.write(f"Save result: {result}")
    
    col_profile, col_graph = st.columns([1, 2])
    
    with col_profile:
        with st.container(border=True):
            st.markdown("""
                <div style='text-align: center;'>
                    <img src='https://api.dicebear.com/7.x/avataaars/svg?seed=Felix' width='100' style='border-radius: 50%;'>
                </div>
            """, unsafe_allow_html=True)
            st.divider()
            st.markdown(f"**📍 Preferred Location:** {st.session_state.get('f_loc', 'All Locations')}")
            st.markdown(f"**🎓 Experience:** {profile.get('years_experience', 0)} Years")
            st.markdown(f"**💼 Role:** {profile.get('current_role', 'N/A')}")
            
            if st.button("✏️ Edit Profile", use_container_width=True):
                go_to_page(2)

    with col_graph:
        with st.container(border=True):
            st.subheader("📈 Skill Gap Analysis (Sample)")
            
            skills = profile.get('skills', [])[:5]
            data = pd.DataFrame({
                'Skill': skills if skills else ['Python', 'SQL', 'Comms', 'Analysis', 'Cloud'],
                'My Level': [8, 7, 9, 6, 4][:len(skills)] if skills else [8, 7, 9, 6, 4],
                'Market Avg': [6, 8, 7, 7, 8][:len(skills)] if skills else [6, 8, 7, 7, 8]
            })
            
            fig = px.line_polar(data, r='My Level', theta='Skill', line_close=True)
            fig.update_traces(fill='toself', line_color='#00CC96')
            fig.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 10])),
                showlegend=False,
                height=300,
                margin=dict(l=40, r=40, t=30, b=30)
            )
            st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("🚀 My Applications")
    
    applied = st.session_state['applied_jobs']
    
    if not applied:
        st.info("You haven't applied to any jobs yet. Go to the Search page!")
    else:
        df_applied = pd.DataFrame(applied)
        st.dataframe(
            df_applied[['title', 'company', 'location', 'applied_date']],
            use_container_width=True,
            hide_index=True
        )

    st.divider()
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("🔍 Find New Jobs", type="primary", use_container_width=True):
            go_to_page(5)

# PAGE 5: JOB SEARCH
def show_page_5():
    # Header with Home and Logout buttons
    col_title, col_home, col_logout = st.columns([4, 1, 1])
    with col_title:
        st.title(f"👋 Jobs for {st.session_state['username']}")
    with col_home:
        st.write("")  # Spacing
        if st.button("🏠 Dashboard", type="secondary", use_container_width=True):
            go_to_page(4)
    with col_logout:
        st.write("")  # Spacing
        if st.button("🚪 Logout", type="secondary", use_container_width=True):
            logout()
    
    # Refresh button below title
    col_refresh, col_spacer = st.columns([1, 5])
    with col_refresh:
        if st.button("🔄 Refresh List", type="primary", use_container_width=True):
            if 'last_filter_hash' in st.session_state:
                del st.session_state['last_filter_hash'] 
            st.rerun()

    with st.expander("🔎 Filter Options", expanded=True):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            loc_input = st.selectbox(
                "📍 Location", 
                options=engine.unique_locations,
                index=engine.unique_locations.index(st.session_state.get('f_loc', 'All Locations')) 
                    if st.session_state.get('f_loc', 'All Locations') in engine.unique_locations else 0
            )
            st.session_state['f_loc'] = loc_input

        with col2:
            type_input = st.multiselect("💼 Work Type", ["Full-time", "Contract", "Internship", "Part-time"], 
                                       default=st.session_state.get('f_type', []))
            st.session_state['f_type'] = type_input

        with col3:
            c_min, c_max = st.columns(2)
            with c_min:
                sal_min = st.number_input("💰 Min Salary", min_value=0, step=100000, 
                                         value=st.session_state.get('f_sal_min', 0))
            with c_max:
                sal_max = st.number_input("💰 Max Salary", min_value=0, step=100000, 
                                         value=st.session_state.get('f_sal_max', 0))
            
            st.session_state['f_sal_min'] = sal_min
            st.session_state['f_sal_max'] = sal_max

    profile = st.session_state['user_profile']
    query = f"{profile.get('summarized_profile', '')} Skills: {', '.join(profile.get('skills', []))}"
    
    active_filters = {
        "location": loc_input,
        "type": type_input,
        "salary_min": sal_min,
        "salary_max": sal_max
    }
    
    current_filter_hash = f"{loc_input}{type_input}{sal_min}{sal_max}"
    
    if 'last_filter_hash' not in st.session_state or st.session_state['last_filter_hash'] != current_filter_hash:
        with st.spinner("Refining matches..."):
            matches = engine.search(query, filters=active_filters, top_k=50) 
            st.session_state['matches'] = matches
            st.session_state['last_filter_hash'] = current_filter_hash
            st.session_state['search_page_num'] = 0
            save_current_state()
    
    all_matches = st.session_state['matches']
    applied_ids = {job['job_id'] for job in st.session_state['applied_jobs']}
    available_matches = [(m, m['score']) for m in all_matches if m['job_id'] not in applied_ids]

    st.divider()

    if not available_matches:
        st.warning("No jobs found with these filters.")
        if st.button("🔙 Back to Dashboard"):
            go_to_page(4)
        return

    items_per_page = 10
    total_matches = len(available_matches)
    total_pages = (total_matches + items_per_page - 1) // items_per_page
    current_page = st.session_state['search_page_num']
    
    start_idx = current_page * items_per_page
    end_idx = start_idx + items_per_page
    page_items_with_score = available_matches[start_idx:end_idx]

    for i, (job, score) in enumerate(page_items_with_score):
        rank = start_idx + i + 1
        
        with st.container(border=True):
            c1, c2 = st.columns([5, 1])
            with c1:
                st.markdown(f"### #{rank} {job['title']}")
                
                def safe_float(val):
                    try:
                        return float(str(val).replace(',', '').replace('$', '').strip())
                    except (ValueError, TypeError):
                        return 0.0

                min_s = safe_float(job.get('min_salary', 0))
                max_s = safe_float(job.get('max_salary', 0))
                cur = job.get('currency', 'IDR')
                period = str(job.get('period', 'YEARLY')).lower().replace("nan", "")

                if min_s > 0 and max_s > 0:
                    salary_text = f"💰 {int(min_s):,} - {int(max_s):,} {cur}/{period}"
                elif min_s > 0:
                    salary_text = f"💰 {int(min_s):,}+ {cur}/{period}"
                else:
                    salary_text = "💰 Salary Hidden"

                st.write(f"🏢 **{job['company']}** | 📍 {job['location']} | 💼 {job['type']} | {salary_text}")
                
                with st.expander("📄 View Full Description"):
                    raw_desc = str(job.get('description', 'No description available'))
                    desc_text = raw_desc.replace("\\n", "\n\n")
                    st.markdown(desc_text)

                job_key = f"chat_{job['job_id']}"
                if job_key not in st.session_state['chat_history']:
                    st.session_state['chat_history'][job_key] = []
                    
                with st.expander("💬 Chat with AI Recruiter"):
                    for msg in st.session_state['chat_history'][job_key]:
                        with st.chat_message(msg["role"]):
                            st.write(msg["content"])

                    if not st.session_state['chat_history'][job_key]:
                        if st.button("✨ Analyze Fit", key=f"btn_{job['job_id']}"):
                            with st.spinner("Analyzing..."):
                                explanation = generate_explanation(profile, job)
                                st.session_state['chat_history'][job_key].append({"role": "assistant", "content": explanation})
                                save_current_state()
                                st.rerun()

                    if prompt := st.chat_input(f"Ask about {job['title']}...", key=f"input_{job['job_id']}"):
                        st.session_state['chat_history'][job_key].append({"role": "user", "content": prompt})
                        with st.spinner("Thinking..."):
                            model = genai.GenerativeModel('gemini-2.5-flash') 
                            full_prompt = f"""
                            Context: User is asking about job '{job['title']}' at '{job['company']}'.
                            Job Description: {job['description']}
                            User Profile: {profile}
                            User Question: {prompt}
                            Answer as a career coach. Keep it short.
                            """
                            response = model.generate_content(full_prompt)
                            st.session_state['chat_history'][job_key].append({"role": "assistant", "content": response.text})
                            save_current_state()
                            st.rerun()
            
            with c2:
                st.metric("Match", f"{int(score * 100)}%")
                st.write("")
                
                if st.button("🚀 Apply", key=f"apply_{job['job_id']}", type="primary"):
                    job_entry = {
                        "job_id": job['job_id'],
                        "title": job['title'],
                        "company": job['company'],
                        "location": job['location'],
                        "applied_date": datetime.now().strftime("%Y-%m-%d")
                    }
                    st.session_state['applied_jobs'].append(job_entry)
                    
                    # DEBUG
                    print(f"\n=== APPLY BUTTON CLICKED ===")
                    print(f"Username: {st.session_state.get('username')}")
                    print(f"Applied jobs count: {len(st.session_state['applied_jobs'])}")
                    
                    with st.spinner("Saving application..."):
                        success = save_current_state()
                    
                    if success:
                        st.toast(f"✅ Applied to {job['company']}!", icon="✅")
                    else:
                        st.toast(f"⚠️ Applied but save failed! Check console.", icon="⚠️")
                    
                    time.sleep(0.5)
                    st.rerun()

    st.divider()
    col_prev, col_info, col_next = st.columns([1, 2, 1])
    
    with col_prev:
        if current_page > 0:
            if st.button("⬅️ Previous 10"):
                st.session_state['search_page_num'] -= 1
                st.rerun()
                
    with col_info:
        st.markdown(f"<div style='text-align: center'>Page <b>{current_page + 1}</b> of <b>{total_pages}</b> ({total_matches} total matches)</div>", 
                   unsafe_allow_html=True)
        
    with col_next:
        if current_page < total_pages - 1:
            if st.button("Next 10 ➡️"):
                st.session_state['search_page_num'] += 1
                st.rerun()

# MAIN ROUTER
if st.session_state['page'] == 1:
    show_page_1()
elif st.session_state['page'] == 101:
    show_page_1L() 
elif st.session_state['page'] == 102:
    show_page_1R() 
elif st.session_state['page'] == 2:
    show_page_2()
elif st.session_state['page'] == 3:
    show_page_3()
elif st.session_state['page'] == 4:
    show_dashboard()
elif st.session_state['page'] == 5:
    show_page_5()
elif st.session_state['page'] == 10: 
    show_page_10()