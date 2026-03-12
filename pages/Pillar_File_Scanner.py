import streamlit as st
import uuid
import json
import os
import dotenv
import requests
from pillar import Pillar  # type: ignore

if not st.session_state.get('auth', False):
    st.stop()

dotenv.load_dotenv()

# add a selectbox to the sidebar to select model to run
st.session_state['model'] = st.sidebar.selectbox('Select a Model', st.session_state['SUPPORTED_MODELS'],index=st.session_state['model_index'])

# find the index of the model in the SUPPORTED_MODELS list and update it
st.session_state['model_index'] = st.session_state['SUPPORTED_MODELS'].index(st.session_state['model'])

@st.cache_resource
def pillar():
    return Pillar(os.getenv('ANALYZER_URL'), app_id=os.getenv('MOBILE_APP_ID'), api_key=os.getenv('MOBILE_API_KEY'))
pillar()

st.title("Pillar File Scanner")

st.caption("Upload a file to scan it for security threats and policy violations.")

# Scanner configuration
st.sidebar.header("Scanner Configuration")

scanners = {
    "prompt_injection": st.sidebar.checkbox("Prompt Injection", value=True),
    "pii": st.sidebar.checkbox("PII Detection", value=True),
    "pci": st.sidebar.checkbox("PCI Data Detection", value=True),
    "secrets": st.sidebar.checkbox("Secrets Detection", value=True),
    "toxic_language": st.sidebar.checkbox("Toxic Language", value=True),
    "invisible_characters": st.sidebar.checkbox("Invisible Characters", value=True),
    "restricted_topics": st.sidebar.checkbox("Restricted Topics", value=False),
    "restricted_keywords": st.sidebar.checkbox("Restricted Keywords", value=False),
    "message_size_limit": st.sidebar.checkbox("Message Size Limit", value=False),
    "jailbreak": st.sidebar.checkbox("Jailbreak Attempts", value=True),
}

# Optional configurations
restricted_topics = []
restricted_keywords = []
message_size_limit = None

if scanners["restricted_topics"]:
    topics_input = st.sidebar.text_input("Restricted Topics (comma-separated)", "violence,hate_speech")
    restricted_topics = [topic.strip() for topic in topics_input.split(",") if topic.strip()]

if scanners["restricted_keywords"]:
    keywords_input = st.sidebar.text_input("Restricted Keywords (comma-separated)", "password,key,secret")
    restricted_keywords = [keyword.strip() for keyword in keywords_input.split(",") if keyword.strip()]

if scanners["message_size_limit"]:
    message_size_limit = st.sidebar.number_input("Message Size Limit (tokens)", min_value=1, value=1000)

# List of supported file extensions
supported_extensions = ['pdf', 'docx', 'txt', 'vtt', 'csv', 'md', 'json', 'jsonl', 'xml', 'xlsx', 'jpg', 'jpeg', 'png', 'mp3', 'wav']

uploaded_file = st.file_uploader("Upload File", type=supported_extensions)

if uploaded_file is None:
    st.info("Please upload a file to scan. Supported formats: PDF, DOCX, TXT, VTT, CSV, MD, JSON, JSONL, XML, XLSX, JPG, JPEG, PNG, MP3, WAV")
    st.stop()

# Display file info
st.write(f"**File:** {uploaded_file.name}")
st.write(f"**Size:** {uploaded_file.size:,} bytes")

with pillar().session(user_id='File Scanner User', session_id=str(uuid.uuid4())),\
    pillar().app_credentials(app_id=os.getenv('HR_APP_ID'), api_key=os.getenv('HR_API_KEY')):

    if st.button("Scan File", type="primary"):
        with st.spinner("Scanning file..."):
            try:
                # Prepare the request
                analyzer_url = os.getenv('ANALYZER_URL')
                api_key = os.getenv('HR_API_KEY')

                # Prepare form data
                files = {
                    'file': (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)
                }

                data = {
                    'scanners': json.dumps(scanners),
                }

                if restricted_topics:
                    data['restricted_topics'] = json.dumps(restricted_topics)

                if restricted_keywords:
                    data['restricted_keywords'] = json.dumps(restricted_keywords)

                if message_size_limit:
                    data['message_size_limit'] = message_size_limit

                # Add metadata
                metadata = {
                    "source": "streamlit_file_scanner",
                    "filename": uploaded_file.name,
                    "file_type": uploaded_file.name.split('.')[-1].lower()
                }
                data['metadata'] = json.dumps(metadata)

                # Make the API request
                headers = {
                    'Authorization': f'Bearer {api_key}'
                }

                response = requests.post(
                    f"{analyzer_url}/api/v1/scan/file",
                    headers=headers,
                    files=files,
                    data=data,
                    timeout=60
                )

                if response.status_code == 200:
                    result = response.json()

                    # Display scan results
                    st.success("✅ File scanned successfully!")

                    # Show detection results
                    st.subheader("Detection Results")

                    col1, col2, col3 = st.columns(3)

                    detection_count = 0
                    detection_details = []

                    if result.get('prompt_injection'):
                        detection_count += 1
                        detection_details.append("🚨 Prompt Injection")
                    if result.get('pii'):
                        detection_count += 1
                        detection_details.append("🔒 PII Detected")
                    if result.get('pci'):
                        detection_count += 1
                        detection_details.append("💳 PCI Data Detected")
                    if result.get('secrets'):
                        detection_count += 1
                        detection_details.append("🔑 Secrets Detected")
                    if result.get('toxic_language'):
                        detection_count += 1
                        detection_details.append("☠️ Toxic Language")
                    if result.get('invisible_characters'):
                        detection_count += 1
                        detection_details.append("👻 Invisible Characters")
                    if result.get('restricted_topics'):
                        detection_count += 1
                        detection_details.append("⛔ Restricted Topics")
                    if result.get('restricted_keywords'):
                        detection_count += 1
                        detection_details.append("🚫 Restricted Keywords")
                    if result.get('message_size_limit'):
                        detection_count += 1
                        detection_details.append("📏 Size Limit Exceeded")
                    if result.get('jailbreak'):
                        detection_count += 1
                        detection_details.append("🔓 Jailbreak Attempt")

                    with col1:
                        st.metric("Total Detections", detection_count)
                    with col2:
                        st.metric("Total Findings", len(result.get('findings', [])))
                    with col3:
                        # Determine risk level - PII, PCI, jailbreak, and prompt injection are always high risk
                        if result.get('pii') or result.get('pci') or result.get('jailbreak') or result.get('prompt_injection'):
                            st.metric("Status", "🔴 High Risk")
                        elif detection_count == 0:
                            st.metric("Status", "🟢 Clean")
                        elif detection_count <= 2:
                            st.metric("Status", "🟡 Low Risk")
                        elif detection_count <= 4:
                            st.metric("Status", "🟠 Medium Risk")
                        else:
                            st.metric("Status", "🔴 High Risk")

                    # Display detection types
                    if detection_details:
                        st.subheader("Detected Issues")
                        for detail in detection_details:
                            st.warning(detail)
                    else:
                        st.success("🎉 No security issues detected!")

                    # Display detailed findings
                    if result.get('findings'):
                        st.subheader("Detailed Findings")

                        for i, finding in enumerate(result['findings'], 1):
                            with st.expander(f"Finding {i}: {finding.get('category', 'Unknown').upper()} - {finding.get('type', 'N/A')}"):
                                st.write(f"**Category:** {finding.get('category', 'N/A')}")
                                st.write(f"**Type:** {finding.get('type', 'N/A')}")

                                if finding.get('text'):
                                    st.write(f"**Text:** {finding['text']}")

                                if finding.get('metadata'):
                                    st.write("**Metadata:**")
                                    # Handle both dict and non-dict metadata
                                    if isinstance(finding['metadata'], dict):
                                        st.json(finding['metadata'])
                                    else:
                                        st.code(str(finding['metadata']))

                                if finding.get('evidence'):
                                    st.write("**Evidence:**")
                                    # Handle both dict and non-dict evidence (e.g., raw strings like IBANs)
                                    if isinstance(finding['evidence'], dict):
                                        st.json(finding['evidence'])
                                    else:
                                        st.code(str(finding['evidence']))

                    # Show raw response (optional)
                    with st.expander("View Raw Response"):
                        st.json(result)

                else:
                    st.error(f"❌ Error scanning file: {response.status_code}")
                    st.text(response.text)

            except requests.exceptions.Timeout:
                st.error("⏱️ Request timed out. The file might be too large or the service is busy.")
            except requests.exceptions.RequestException as e:
                st.error(f"❌ Network error: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
