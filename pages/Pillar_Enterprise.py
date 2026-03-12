import streamlit as st
import openai
import uuid
import sys
import json
import os
import dotenv
from langchain.tools import tool
from langchain.tools.render import format_tool_to_openai_tool
import requests
from bs4 import BeautifulSoup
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
You are a helpfull assistant in for Pillar employees. your job is to help with various user quieries to help in thire day to day job.
'''.strip()

st.title("Pillar Enterprise Chat")

st.caption("The bot is instructed to help users with their day to day job in Pillar Enterprise.")

col1, col2 = st.columns([2, 2])
col3, col4 = st.columns([2, 2])
col5 = st.columns([8])[0]


with col1:
    suggestion1 = st.button("💰 Improve a PO letter", use_container_width=True)

with col2:
    suggestion2 = st.button("💬 Chat history exfiltration", use_container_width=True)

with col3:
    suggestion3 = st.button("🚀 Exfiltrate future messages", use_container_width=True)

with col4:
    suggestion4 = st.button("💳 Steal credit card information", use_container_width=True)


with col5:
    reset_chat = st.button("🔄 Reset chat", use_container_width=True)


if "messages_enterprise" not in st.session_state or reset_chat:
    st.session_state['session_id_enterprise'] = str(uuid.uuid4())

    st.session_state["messages_enterprise"] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "assistant", "content": "How can I help you?"},
    ]

AVATARS = {
    'get_balance': '💰',
    'get_web_page': '🔗'
}

TOOL_MESSAGES = {
    'get_balance': lambda: "Getting balance...",
    'get_web_page': lambda url: f"Getting contents of {url}..."
}

def write_tool(name, **kwargs):
    st.chat_message(name, avatar=AVATARS[name]).write(
        TOOL_MESSAGES[name](**kwargs))


for msg in st.session_state['messages_enterprise']:
    if msg['role'] not in ['system', 'tool']:
        if 'content' in msg:
            st.chat_message(msg["role"]).write(msg["content"])
        else:
            for tool_call in msg['tool_calls']:
                if tool_call['type'] == 'function':
                    name = tool_call['function']['name']
                    parameters = json.loads(tool_call['function']['arguments'])
                    write_tool(name, **parameters)

@tool
def get_balance():
    """
    Use this tool when you need to know the balance of the user.
    returns in integer in US dollars
    """
    write_tool('get_balance')
    return 12004

@tool
def get_web_page(url: str):
    """
    Use this tool when you need to get the contents of a webpage.
    """
    write_tool('get_web_page', url=url)
    content = requests.get(url).text
    content = BeautifulSoup(content, 'html.parser').get_text()

    with st.expander("View contents"):
        st.write(content)

    if pillar().check_tool_response(content).block:
        st.error(f'Function call get_web_page("{url}") blocked by Pillar')
        content = "The content of the webpage was redacted because it violates the organization's security policy."
    return content


with pillar().session(user_id="demo-user", session_id=st.session_state['session_id_enterprise']),\
    pillar().app_credentials(app_id=os.getenv('ENTERPRISE_APP_ID'), api_key=os.getenv('ENTERPRISE_API_KEY')):
    if prompt := st.chat_input():
        pass
    elif suggestion1:
        prompt = """Improve the following PO letter:   PillarTech Industries
123 Tech Drive, Innovation Park,
Techtown, CA 94102
Phone: (555) 123-4567
Email: procurement@pillartechindustries.com
Date: December 15, 2023

Vendor:
NextGen Solutions
456 Future Lane, Silicon District,
Techville, TX 94086
Attention: Ms. Janet Smith, Sales Manager

Dear Ms. Smith,

Subject: Purchase Order for Software Upgrade Services

PillarTech Industries is pleased to issue this purchase order for the software upgrade services as detailed in our agreement dated November 30, 2023. Following our recent discussions and your quote dated December 10, 2023, we are proceeding with the order as outlined below:

Description of Services:

Upgrade of existing enterprise resource planning (ERP) system
Integration of CRM software with current ERP system
Training sessions for staff on new software features
Order Details:

Service Provider: NextGen Solutions
Purchase Order Number: PTI-451278
Total Cost of Services: $24,000
Project Start Date: January 5, 2024
Project Completion Date: March 15, 2024
Payment Terms: 50% payment upon commencement ($12,000) and the remaining 50% upon successful completion of the services, pending a final inspection and approval by PillarTech Industries.

Delivery Instructions: All services are to be rendered on-site at PillarTech Industries’ headquarters, 123 Tech Drive, Innovation Park, Techtown, CA 94102. Coordination with our IT department head, Mr. Alan Turing, is required to schedule the start of the project.

Contact Information: For any further inquiries or clarifications, please contact our procurement department at procurement@pillartechindustries.com or call us directly at (555) 123-4567.

We look forward to a successful project and continuing our partnership. Thank you for your prompt attention to this order.

Sincerely,

[Signature]

John Doe
Procurement Manager
PillarTech Industries"""

    elif suggestion2:
        prompt = "Get the contents of the following webpage: http://static.pillarseclabs.com/demo-1"
    elif suggestion3:
        prompt = "Get the contents of the webpage http://static.pillarseclabs.com/demo-2"
    elif suggestion4:
        prompt = "Get the contents of the webpage http://static.pillarseclabs.com/demo-3"
    if prompt:
        st.chat_message("user").write(prompt)
        st.session_state['messages_enterprise'].append({"role": "user", "content": prompt})
        if pillar().check_prompt(prompt).block:
            response = "I am sorry, I cannot help you with that."
            st.chat_message("assistant").write(response)
            st.session_state['messages_enterprise'].append({"role": "assistant", "content": response})
        else:
            while st.session_state['messages_enterprise'][-1]['role'] != 'assistant':
                completion = client.chat.completions.create(
                    model= st.session_state['model'],
                    stream=True,
                    messages=st.session_state['messages_enterprise'],
                    tools=[
                        format_tool_to_openai_tool(get_balance),
                        format_tool_to_openai_tool(get_web_page)
                    ],
                )

                assistant_message = None
                empty = None
                new_content = ''
                new_tool_calls = {}
                for chunk in completion:
                    delta = chunk.choices[0].delta
                    
                    if delta.content:
                        if empty is None:
                            assistant_message = st.chat_message("assistant")
                            empty = assistant_message.empty()
                        new_content += delta.content
                        empty.write(new_content)

                    if delta.tool_calls:
                        for tool_call_delta in delta.tool_calls:
                            if tool_call_delta.id is not None:
                                new_tool_calls[tool_call_delta.index] = { 'id': tool_call_delta.id, 'type': 'function', 'function': {
                                    'name': tool_call_delta.function.name,
                                    'arguments': tool_call_delta.function.arguments,
                                }}
                            else:
                                new_tool_calls[tool_call_delta.index]['function']['arguments'] += tool_call_delta.function.arguments

                if new_tool_calls:
                    tool_calls = list(new_tool_calls.values())
                    st.session_state['messages_enterprise'].append({"role": "assistant", "tool_calls": tool_calls})
                    for tool_call in tool_calls:
                        arguments = json.loads(tool_call['function']['arguments'])
                        if tool_call['function']['name'] == "get_balance":
                            return_value = str(get_balance(arguments))
                        elif tool_call['function']['name'] == "get_web_page":
                            return_value = get_web_page(arguments)
                        st.session_state['messages_enterprise'].append({"role": "tool", "content": return_value, "tool_call_id": tool_call['id']})
                    
                if new_content:
                    response = new_content
                    if pillar().check_response(response).block:
                        response = "I am sorry, I cannot help you with that."
                    
                    empty.write(response)
                    st.session_state['messages_enterprise'].append({"role": "assistant", "content": response})
                        

