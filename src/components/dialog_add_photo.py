import streamlit as st
from PIL import Image


def _set_photo_tab(name):
    st.session_state.photo_tab = name


@st.dialog("Capture or upload photos")
def add_photos_dialog():
    st.write('Add classroom photos to scan for attendance')

    st.session_state.setdefault('attendance_images', [])
    st.session_state.setdefault('photo_tab', 'camera')
    st.session_state.setdefault('cam_counter', 0)
    st.session_state.setdefault('upload_counter', 0)

    current = st.session_state.photo_tab
    t1, t2 = st.columns(2)

    with t1:
        st.button('Camera', key='photo_tab_camera',
                  type='primary' if current == 'camera' else 'tertiary',
                  width='stretch', on_click=_set_photo_tab, args=('camera',))
    with t2:
        st.button('Upload photos', key='photo_tab_upload',
                  type='primary' if current == 'upload' else 'tertiary',
                  width='stretch', on_click=_set_photo_tab, args=('upload',))

    if current == 'camera':
        cam_photo = st.camera_input(
            'Take Snapshot',
            key=f"dialog_cam_{st.session_state.cam_counter}",
        )
        if cam_photo:
            st.session_state.attendance_images.append(Image.open(cam_photo).convert("RGB"))
            st.session_state.cam_counter += 1      # new key -> fresh camera widget
            st.toast('Photo Captured')
            st.rerun(scope="fragment")             # stay inside the dialog

    else:
        uploaded_files = st.file_uploader(
            'Choose image files',
            type=['jpg', 'png', 'jpeg'],
            accept_multiple_files=True,
            key=f"dialog_upload_{st.session_state.upload_counter}",
        )
        if uploaded_files:
            for f in uploaded_files:
                st.session_state.attendance_images.append(Image.open(f).convert("RGB"))
            st.session_state.upload_counter += 1   # new key -> uploader resets, no duplicates
            st.toast(f'{len(uploaded_files)} photo(s) uploaded')
            st.rerun(scope="fragment")

    st.caption(f"{len(st.session_state.attendance_images)} photo(s) added so far")
    st.divider()
    if st.button('Done', type='primary', width='stretch'):
        st.rerun()                                 # full rerun closes the dialog