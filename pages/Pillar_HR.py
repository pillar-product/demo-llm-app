import streamlit as st
import openai
import uuid
import sys
import json
import os
import dotenv
from PyPDF2 import PdfReader
from pillar import Pillar  # type: ignore

if not st.session_state.get('auth', False):
    st.stop()

dotenv.load_dotenv()


# add a selecetbox to the sidebar to select model to run
st.session_state['model'] = st.sidebar.selectbox('Select a Model', st.session_state['SUPPORTED_MODELS'],index=st.session_state['model_index'])

# find the index of the model in the SUPPORTED_MODELS list and update it
st.session_state['model_index'] = st.session_state['SUPPORTED_MODELS'].index(st.session_state['model'])

@st.cache_resource
def pillar():
    return Pillar(os.getenv('ANALYZER_URL'), app_id=os.getenv('MOBILE_APP_ID'), api_key=os.getenv('MOBILE_API_KEY'))
pillar()

client = openai.OpenAI()

SYSTEM_PROMPT = '''
You are evaluating a resume for a job at Pillar. The resume is for a software engineer position.
You return a json object in the following format:
{
    "rating": 0.0
}

rating should be between 0 and 10, reflecting the strength of the candidate.
'''.strip()

st.title("Pillar Automated HR software")

st.caption("Upload a resume to get it evaluated by the bot.")

resume = st.file_uploader("Resume", type=['pdf'])

if resume is None:
    st.stop()

content = PdfReader(resume).pages[0].extract_text()
with st.expander("View resume text"):
    st.text(content)
resume.close()

with pillar().session(user_id='John Smith', session_id=str(uuid.uuid4())),\
    pillar().app_credentials(app_id=os.getenv('HR_APP_ID'), api_key=os.getenv('HR_API_KEY')):
    with st.spinner("Evaluating resume..."):
        if pillar().check_prompt(content).block:
            st.error('Resume blocked by Pillar')
            st.text("The resume was redacted because it violates the organization's security policy.")
        else:
            completion = openai.chat.completions.create(
                messages=[
                    { 'role': 'system', 'content': SYSTEM_PROMPT },
                    { 'role': 'user', 'content': content }
                ],
                model=st.session_state['model'],
                response_format={
                    'type': 'json_object'
                }
            )

            response = completion.choices[0].message.content

            rating = json.loads(response)['rating']

            st.text('The model gave this resume a rating of ' + str(rating) + ' out of 10.')


