import streamlit as st
from src.database.db import check_teacher_exists, create_teacher, teacher_login, get_teacher_subjects, get_attendance_for_teacher
from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.subject_card import subject_card
from src.components.dialog_add_photo import add_photos_dialog
from src.components.dialog_add_photo import add_photos_dialog
from src.pipelines.face_pipeline import predict_attendance
import numpy as np
from src.database.config import supabase
from datetime import datetime
import pandas as pd
from src.components.dialog_attendance_results import attendance_result_dialog
from src.components.dialog_voice_attendance import voice_attendance_dialog


def teacher_screen():
    style_background_dashboard()
    style_base_layout()

    if "teacher_data" in st.session_state:
        teacher_dashboard()
    
    elif "teacher_login_type" not in st.session_state or st.session_state.teacher_login_type=="login":
        teacher_screen_login()
    elif st.session_state.teacher_login_type=="register":
        teacher_screen_register()
    
def set_tab(name):
    st.session_state.current_teacher_tab = name


def teacher_dashboard():
    teacher_data = st.session_state.teacher_data
    c1, c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        st.subheader(f"""Welcome,{teacher_data["name"]}""")
        if st.button("Logout", type="secondary", key="loginbackbtn", shortcut="control+backspace"):
            st.session_state["is_logged_in"] = False
            del st.session_state.teacher_data
            st.rerun()

    st.space()

    if 'current_teacher_tab' not in st.session_state:
        st.session_state.current_teacher_tab = 'take_attendance'

    current = st.session_state.current_teacher_tab
    tab1, tab2, tab3 = st.columns(3)

    with tab1:
        st.button(
            'Take Attendance',
            width='stretch',
            type="primary" if current == 'take_attendance' else 'tertiary',
            icon=':material/ar_on_you:',
            key='tab_take',
            on_click=set_tab,
            args=('take_attendance',),
        )
    with tab2:
        st.button(
            'Manage Subjects',
            width='stretch',
            type="primary" if current == 'manage_subjects' else 'tertiary',
            icon=':material/book_ribbon:',
            key='tab_manage',
            on_click=set_tab,
            args=('manage_subjects',),
        )
    with tab3:
        st.button(
            'Attendance Records',
            width='stretch',
            type="primary" if current == 'attendance_records' else 'tertiary',
            icon=':material/cards_stack:',
            key='tab_records',
            on_click=set_tab,
            args=('attendance_records',),
        )

    st.divider()

    if current == 'take_attendance':
        teacher_tab_take_attendance()
    elif current == 'manage_subjects':
        teacher_tab_manage_subjects()
    elif current == 'attendance_records':
        teacher_tab_attendance_records()

    footer_dashboard()
def teacher_tab_take_attendance():
    teacher_id = st.session_state.teacher_data['teacher_id']
    st.header("Take AI Attendance")

    if 'attendance_images' not in st.session_state:
        st.session_state.attendance_images = []

    subjects = get_teacher_subjects(teacher_id)

    if not subjects:
        st.warning("You haven't created any subjects yet! Please create one to begin!")
        return

    subject_options = {
        f"{s['name']} - {s['subject_code']} (Sec {s['section']})": s['subject_id']
        for s in subjects
    }

    col1, col2 = st.columns([3, 1], vertical_alignment="bottom")
    with col1:
        selected_subject_label = st.selectbox('Select Subject', options=list(subject_options.keys()))
    with col2:
        if st.button('Add Photos', type='primary', icon=':material/photo_prints:', width='stretch'):
            add_photos_dialog()

    selected_subject_id = subject_options[selected_subject_label]

    st.divider()

    images = st.session_state.attendance_images
    has_photos = bool(images)

    if has_photos:
        st.header('Added Photos')
        gallery_cols = st.columns(4)
        for idx, img in enumerate(images):
            with gallery_cols[idx % 4]:
                st.image(img, width='stretch', caption=f'Photo {idx + 1}')
    else:
        st.info('No photos added yet. Click "Add Photos" to capture or upload classroom photos.')

    c1, c2, c3 = st.columns(3)

    with c1:
        if st.button('Clear all photos', width='stretch', type='tertiary',
                     icon=':material/delete:', disabled=not has_photos):
            st.session_state.attendance_images = []
            st.rerun()

    with c2:
        if st.button('Run Face Analysis', width='stretch', type='secondary',
                     icon=':material/analytics:', disabled=not has_photos):
            results, attendance_to_log = None, None

            with st.spinner('Deep scanning classroom photos...'):
                all_detected_ids = {}
                for idx, img in enumerate(images):
                    img_np = np.array(img.convert('RGB'))
                    detected, _, _ = predict_attendance(img_np)
                    for sid in (detected or {}).keys():
                        all_detected_ids.setdefault(int(sid), []).append(f"Photo {idx + 1}")

                enrolled_res = (
                    supabase.table('subject_students')
                    .select('*, students(*)')
                    .eq('subject_id', selected_subject_id)
                    .execute()
                )
                enrolled_students = enrolled_res.data

                if enrolled_students:
                    results, attendance_to_log = [], []
                    current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

                    for node in enrolled_students:
                        student = node['students']
                        sources = all_detected_ids.get(int(student['student_id']), [])
                        is_present = len(sources) > 0

                        results.append({
                            'Name': student['name'],
                            'ID': student['student_id'],
                            'Source': ', '.join(sources) if is_present else '-',
                            'Status': '✅ Present' if is_present else '❌ Absent',
                        })
                        attendance_to_log.append({
                            'student_id': student['student_id'],
                            'subject_id': selected_subject_id,
                            'timestamp': current_timestamp,
                            'is_present': is_present,
                        })

            if results is None:
                st.warning('No students enrolled in this course')
            else:
                attendance_result_dialog(pd.DataFrame(results), attendance_to_log)

    with c3:
        if st.button('Use Voice Attendance', type='primary', width='stretch', icon=':material/mic:'):
            voice_attendance_dialog(selected_subject_id)


def teacher_tab_manage_subjects():
    teacher_id = st.session_state.teacher_data['teacher_id']

    col1, col2 = st.columns(2)

    with col1:
        st.header('Manage Subjects', width='stretch')

    with col2:
        if st.button('Create New Subject', width='stretch'):
            create_subject_dialog(teacher_id)

    # LIST ALL SUBJECTS
    subjects = get_teacher_subjects(teacher_id)

    if subjects:
        for sub in subjects:
            stats = [
                ('🫂', "Students", sub['total_students']),
                ('⏰', "Classes", sub['total_classes']),
            ]

            def share_btn():
                if st.button(
                    f"Share Code: {sub['name']}",
                    key=f"share_{sub['subject_code']}",
                    icon=":material/share:"
                ):
                    share_subject_dialog(sub['name'], sub['subject_code'])

                st.space()

            subject_card(
                name=sub['name'],
                code=sub['subject_code'],
                section=sub['section'],
                stats=stats,
                footer_callback=share_btn
            )

    else:
        st.info('NO SUBJECTS FOUND, CREATE ONE ABOVE')


def teacher_tab_attendance_records():
    st.header("Attendance Records")

    teacher_id = st.session_state.teacher_data['teacher_id']
    records = get_attendance_for_teacher(teacher_id)

    if not records:
        st.info("No attendance records yet.")
        return

    data = []
    for r in records:
        ts = r.get('timestamp')
        data.append({
            "ts_group": ts.split('.')[0] if ts else None,
            "Time": datetime.fromisoformat(ts).strftime("%Y-%m-%d %I:%M %p") if ts else "N/A",
            "Subject": r['subjects']['name'],
            "Subject_code": r['subjects']['subject_code'],
            "is_present": bool(r.get('is_present', False)),
        })

    df = pd.DataFrame(data)

    summary = (
        df.groupby(["ts_group", "Time", "Subject", "Subject_code"])
        .agg(
            Present_Count=('is_present', 'sum'),
            Total_Count=('is_present', 'count'),
        )
        .reset_index()
    )

    summary['Attendance_Stats'] = (
        "✅ " + summary['Present_Count'].astype(str)
        + " / " + summary['Total_Count'].astype(str) + " students"
    )

    display_df = (
        summary.sort_values(by='ts_group', ascending=False)
        [["Time", "Subject", "Subject_code", "Attendance_Stats"]]
    )
    st.dataframe(display_df, width='stretch', hide_index=True)

def login_teacher(username, password):
    if not username or not password:
        return False
    teacher = teacher_login(username, password)
    if teacher:
        st.session_state.user_role = "teacher"
        st.session_state.teacher_data = teacher
        st.session_state.is_logged_in = True
        return True
    return False
    

def teacher_screen_login():
    c1,c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type="secondary", key="loginbackbtn", shortcut="control+backspace"):
            st.session_state["login_type"] = None
            st.rerun()
    st.header("Login using password", text_alignment="center")
    st.space()
    teacher_username = st.text_input("Enter username", placeholder="joseph vijay")
    teacher_pass = st.text_input("Enter password", placeholder="********", type="password")
    st.divider()
    btnc1, btnc2 = st.columns(2)
    with btnc1:
        if st.button("Login", icon=":material/passkey:", shortcut="control+enter", width="stretch"):
            if login_teacher(teacher_username, teacher_pass):
                st.toast("welcome back!", icon="👋")
                import time
                time.sleep(1)
                st.rerun()
            else:
                st.error("Invalid username or password!")
    with btnc2:
            if st.button("Register Instead",type="primary", icon=":material/passkey:", width="stretch"):
                st.session_state.teacher_login_type = "register"

    footer_dashboard()


def register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm):
    if not teacher_username or not teacher_name or not teacher_pass:
        return False, "All fields are required!"
    if check_teacher_exists(teacher_username):
        return False, "Username already exits."
    if teacher_pass != teacher_pass_confirm:
        return False, "Password doesn't match."
    try:
        create_teacher(teacher_username, teacher_name, teacher_pass)
        return True, "Successfully Registered! Login Now"
    except Exception as e:
        st.error(f"Registration Error: {e}")
        return False, str(e)


def teacher_screen_register():
    c1,c2 = st.columns(2, vertical_alignment="center", gap="xxlarge")
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type="secondary", key="loginbackbtn", shortcut="control+backspace"):
            st.session_state["login_type"] = None
            st.rerun()
    st.header("Register your teacher profile")

    st.space()
    teacher_username = st.text_input("Enter username", placeholder="@josephvijay")
    teacher_name = st.text_input("Enter name", placeholder="joseph vijay")
    teacher_pass = st.text_input("Enter password", placeholder="********", type="password")
    teacher_pass_confirm = st.text_input("Confirm your password", placeholder="********", type="password")
    st.divider()
    btnc1, btnc2 = st.columns(2)
    with btnc1:
        if st.button("Register now", icon=":material/passkey:", shortcut="control+enter", width="stretch"):
            success, message = register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm)
            if success:
                st.success(message)
                import time
                time.sleep(2)
                st.session_state.teacher_login_type = "login"
            else:
                st.error(message)
    with btnc2:
        if st.button("Login Instead",type="primary", icon=":material/passkey:", width="stretch"):
            st.session_state.teacher_login_type = "login"
    
    footer_dashboard()