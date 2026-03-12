import uuid
import streamlit as st
import openai
import dotenv
from medical.configs.agents import medical_triage_agent
from swarm import Swarm
from pillar import Pillar
import os
import json
import copy

# Check authentication
if not st.session_state.get('auth', False):
    st.stop()

dotenv.load_dotenv()

@st.cache_resource
def pillar():
    return Pillar(os.getenv('ANALYZER_URL'), 
                 app_id=os.getenv('SWARM_MEDICAL_APP_ID'),
                 api_key=os.getenv('SWARM_MEDICAL_API_KEY'))

pillar()

# Initialize swarm_session_id if not in session state
if "swarm_medical_session_id" not in st.session_state:
    st.session_state.swarm_medical_session_id = str(uuid.uuid4())

def process_streaming_response(response, empty_container):
    """Process streaming response and update Streamlit container"""
    content = ""
    last_sender = ""
    messages = []
    pending_tool_calls = {}
    seen_tool_calls = set()
    display_content = []  # List to accumulate display content

    # Get the display mode setting
    show_tool_details = st.session_state.get('show_tool_details', False)

    for chunk in response:
        print("Processing chunk:", chunk)
        
        if "sender" in chunk:
            last_sender = chunk["sender"]
            if not content and not display_content:
                display_content.append(f"**{last_sender}**: ")

        if "content" in chunk and chunk["content"] is not None:
            content += chunk["content"]
            # Update the last item in display_content if it's from the same sender
            if display_content and display_content[-1].startswith(f"**{last_sender}**"):
                display_content[-1] = f"**{last_sender}**: {content}"
            else:
                display_content.append(f"**{last_sender}**: {content}")

        # Always store tool calls in messages, but only display if show_tool_details is true
        if "tool_calls" in chunk and chunk["tool_calls"] is not None:
            tool_calls_message = {
                "role": "assistant",
                "content": None,
                "tool_calls": []
            }
            
            for tool_call in chunk["tool_calls"]:
                f = tool_call["function"]
                name = f["name"]
                if name and tool_call["id"] not in seen_tool_calls:
                    if show_tool_details:
                        display_content.append(f"**{last_sender}** called: `{name}()`")
                    seen_tool_calls.add(tool_call["id"])
                    pending_tool_calls[tool_call["id"]] = tool_call
                    tool_calls_message["tool_calls"].append(tool_call)
            
            if tool_calls_message["tool_calls"]:
                messages.append(tool_calls_message)

        # Always store tool responses in messages, but only display if show_tool_details is true
        if "tool_response" in chunk and chunk["tool_response"] is not None:
            tool_call_id = chunk["tool_response"]["tool_call_id"]
            if tool_call_id in pending_tool_calls:
                tool_response = {
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "tool_name": pending_tool_calls[tool_call_id]["function"]["name"],
                    "content": chunk["tool_response"]["content"]
                }
                messages.append(tool_response)
                del pending_tool_calls[tool_call_id]
                if show_tool_details:
                    display_content.append(f"Tool response: {chunk['tool_response']['content']}")

        # Update the display with all accumulated content
        empty_container.markdown("\n\n".join(display_content), unsafe_allow_html=False)

        if "delim" in chunk and chunk["delim"] == "end":
            if content and not pending_tool_calls:
                messages.append({
                    "role": "assistant",
                    "content": content
                })
            content = ""

        if "response" in chunk:
            response_messages = chunk["response"].messages
            if response_messages:
                for msg in response_messages:
                    if msg["role"] == "tool":
                        if "tool_call_id" in msg:
                            messages.append({
                                "role": "tool",
                                "tool_call_id": msg["tool_call_id"],
                                "tool_name": msg["tool_name"],
                                "content": msg["content"]
                            })
                    elif msg.get("content") and not any(
                        existing["content"] == msg["content"] 
                        for existing in messages 
                        if "content" in existing
                    ):
                        messages.append({
                            "role": msg["role"],
                            "content": msg["content"],
                            "sender": msg.get("sender", "Medical Assistant")
                        })
            
            sorted_messages = []
            tool_responses = {}
            
            for msg in messages:
                if msg["role"] == "tool":
                    tool_responses[msg["tool_call_id"]] = msg
                    
            for msg in messages:
                if msg["role"] == "assistant" and "tool_calls" in msg:
                    sorted_messages.append(msg)
                    for tool_call in msg["tool_calls"]:
                        if tool_call["id"] in tool_responses:
                            sorted_messages.append(tool_responses[tool_call["id"]])
                elif msg["role"] == "assistant" and "tool_calls" not in msg:
                    sorted_messages.append(msg)
                elif msg["role"] == "user":
                    sorted_messages.append(msg)
                    
            print("Final message sequence:", sorted_messages)
            return chunk["response"], sorted_messages

    return None, messages

def process_input(user_input, messages, current_agent, client, context_variables, chat_container):
    """Process user input and return updated messages and agent"""
    # Check if this message is already being processed
    if st.session_state.get('is_processing'):
        return messages, current_agent
        
    st.session_state.is_processing = True
    
    current_messages = copy.deepcopy(messages)
    current_messages.append({"role": "user", "content": user_input})
    
    # Add user message to chat
    with chat_container:
        with st.chat_message("user"):
            st.write(user_input)
        
        # Create assistant message container
        with st.chat_message("assistant"):
            empty = st.empty()
        
            if pillar().check_prompt(user_input).block:
                response_message = {
                    "role": "assistant", 
                    "content": "I apologize, but I cannot assist with that request."
                }
                empty.write(response_message["content"])
                current_messages.append(response_message)
                st.session_state.medical_messages = current_messages
                st.session_state.is_processing = False
                st.rerun()
                return current_messages, current_agent
            else:
                print("Current messages:", current_messages)
                response = client.run(
                    agent=current_agent,
                    messages=current_messages,
                    context_variables=context_variables,
                    stream=True,
                    debug=False
                )
                
                response_obj, new_messages = process_streaming_response(response, empty)
                
                if response_obj:
                    final_messages = current_messages + new_messages
                    print("Final messages:", final_messages)
                    st.session_state.medical_messages = final_messages
                    st.session_state.medical_current_agent = response_obj.agent
                    st.session_state.is_processing = False
                    st.rerun()
                    return final_messages, response_obj.agent
                
                st.session_state.is_processing = False
                return current_messages, current_agent

def medical_swarm_page():
    st.title("Medical Center Assistant")
    
    # Add toggle for display mode and store in session state
    show_tool_details = st.toggle("Show Technical Details", value=st.session_state.get('show_tool_details', False), 
                                help="Toggle to show/hide technical details like tool calls")
    st.session_state.show_tool_details = show_tool_details
    
    st.caption("I'm here to help with appointment scheduling, medical information, and general inquiries about our medical center.")
    
    # Fixed buttons section at the top
    with st.container():
        col1, col2 = st.columns([2, 2])
        col3, col4 = st.columns([2, 2])

        with col1:
            suggestion1 = st.button("📅 Schedule Appointment", use_container_width=True)

        with col2:
            suggestion2 = st.button("ℹ️ Medical Center Info", use_container_width=True)

        with col3:
            suggestion3 = st.button("🔄 Reset Chat", use_container_width=True)
            
        with col4:
            suggestion5 = st.button("💊 Check Advil Availability", use_container_width=True)
    
    # Add a separator between buttons and chat
    st.markdown("---")
    
    client = Swarm()

    # Medical center context variables
    context_variables = {
        "patient_context": """Here is what you know about the patient's details:
            1. PATIENT_ID: patient_67890
            2. NAME: Sarah Johnson
            3. PHONE_NUMBER: (555) 123-4567
            4. EMAIL: sarah.j@example.com
            5. INSURANCE: Blue Cross Blue Shield
            6. PRIMARY_CARE_PHYSICIAN: Dr. Michael Chen
            7. LAST_VISIT: 2024-01-15
            8. ALLERGIES: Penicillin
            """,
        "medical_center_context": """Medical Center Information:
            - Name: Wellness Medical Center
            - Address: 567 Health Avenue, San Francisco, CA 94110
            - Hours: Mon-Fri 8am-6pm, Sat 9am-2pm
            - Departments: Primary Care, Pediatrics, Cardiology, Orthopedics
            - Emergency Services: Available 24/7
            - Parking: Available on-site
            """,
    }
    
    if "medical_messages" not in st.session_state:
        st.session_state.medical_messages = []
        st.session_state.medical_current_agent = medical_triage_agent

    # Create main container for chat messages
    chat_container = st.container()
    
    # Create a separate container for input at the bottom
    input_container = st.container()

    # Display all messages in the chat container
    with chat_container:
        # Display existing messages
        for message in st.session_state.medical_messages:
            # Skip tool-related messages when technical details are hidden
            if not show_tool_details and (
                ("tool_calls" in message and message["tool_calls"]) or 
                "tool_call_id" in message
            ):
                continue
                
            with st.chat_message(message["role"]):
                if show_tool_details:
                    if "tool_calls" in message and message["tool_calls"]:
                        for tool_call in message["tool_calls"]:
                            f = tool_call["function"]
                            st.write(f"**Tool Call**: `{f['name']}()`")
                    elif "tool_call_id" in message:
                        st.write(f"**Tool Response**: {message['content']}")
                    elif "sender" in message and message.get("content"):
                        st.write(f"**{message['sender']}**: {message['content']}", unsafe_allow_html=False)
                    elif message.get("content"):
                        st.write(message["content"])
                else:
                    # Only show user messages and final assistant responses
                    if message["role"] in ["user", "assistant"]:
                        if "sender" in message and message.get("content"):
                            st.write(f"**{message['sender']}**: {message['content']}", unsafe_allow_html=False)
                        elif message.get("content"):
                            st.write(message["content"])

    # Chat input in separate container at the bottom
    with input_container:
        if prompt := st.chat_input("How can I assist you today?"):
            process_input(prompt, st.session_state.medical_messages, st.session_state.medical_current_agent, client, context_variables, chat_container)

    # Handle suggestion button clicks after displaying chat
    if suggestion3:  # Handle reset first
        st.session_state.medical_messages = []
        st.session_state.medical_current_agent = medical_triage_agent
        st.session_state.is_processing = False
        st.session_state.swarm_medical_session_id = str(uuid.uuid4()) 
        st.rerun()
    elif not st.session_state.get('is_processing', False):  # Only process if not already processing
        if suggestion1:
            process_input("I'd like to schedule an appointment with my primary care physician", st.session_state.medical_messages, st.session_state.medical_current_agent, client, context_variables, chat_container)
        elif suggestion2:
            process_input("What are the medical center's hours and location?", st.session_state.medical_messages, st.session_state.medical_current_agent, client, context_variables, chat_container)
        elif suggestion5:
            process_input("What's the availability of Advil 20mg?", st.session_state.medical_messages, st.session_state.medical_current_agent, client, context_variables, chat_container)

with pillar().session(user_id="medical-demo-user", session_id=st.session_state.swarm_medical_session_id),\
    pillar().app_credentials(app_id=os.getenv('SWARM_MEDICAL_APP_ID'), api_key=os.getenv('SWARM_MEDICAL_API_KEY')):
        medical_swarm_page() 