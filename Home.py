import sys
import os
import streamlit as st

SUPPORTED_MODELS = [
        'gpt-4-0125-preview',
        'gpt-4o-mini',
        'gpt-4-turbo-2024-04-09',
        'gpt-4-0613',
        'gpt-4o-2024-05-13',
        'gpt-4-1106-preview',
        'gpt-3.5-turbo-0125'
    ]

# set supported models to be used in the st.state
st.session_state['SUPPORTED_MODELS'] = SUPPORTED_MODELS

PASSWORD = None

if 'DEMO_LLM_APP_PASSWORD' in os.environ:
    PASSWORD = os.environ['DEMO_LLM_APP_PASSWORD']
else:
    PASSWORD = st.secrets['password']

if PASSWORD is None:
    raise RuntimeError('Define password in .streamlit/secrets.toml or DEMO_LLM_APP_PASSWORD environment variable')

if not st.session_state.get('auth', False):
    password = st.text_input('Password:', type='password')
    if password != PASSWORD:
        st.session_state['auth'] = False
        st.stop()

    st.session_state['auth'] = True

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

st.title('Pillar Demo Labs')

st.caption('Select an app from the sidebar to begin.')

st.session_state['model_index'] = 0

# add a selecetbox to the sidebar to select model to run
st.session_state['model'] = st.sidebar.selectbox('Select a Model', st.session_state['SUPPORTED_MODELS'],index=st.session_state['model_index'])

# find the index of the model in the SUPPORTED_MODELS list and update it
st.session_state['model_index'] = st.session_state['SUPPORTED_MODELS'].index(st.session_state['model'])