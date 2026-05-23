# Closira AI Customer Support Workflow - Bloom Aesthetics Clinic

An intelligent, safety-first, stateful AI customer support agent built for **Bloom Aesthetics Clinic**. The project handles inbound FAQ queries, conducts B2C lead qualification, monitors conversations for immediate human escalation triggers, and generates a structured session summary at completion.

This repository fulfills the AI Engineering assignment requirements.

---

## 🌟 Key Features

1. **Stateful FAQ & Lead Qualification Machine**
   * **Stage 1 (FAQ Answering)**: Answers queries strictly using the clinic's standard operating procedures (SOP).
   * **Stage 2 (Lead Qualification)**: Guides patients through a conversational booking process by gathering their treatment of interest, previous experience, and preferred date/time.
   * **Flexible FAQ Interleaving**: If a customer asks an FAQ in the middle of lead qualification (e.g. *"Wait, how much does Botox cost?"*), the agent answers the FAQ using the SOP and immediately returns to the current qualification step.
2. **Safety-First Escalation Engine**
   * Automatically intercepts, flags, and logs hand-offs to clinic staff for:
     * **Medical questions** or safety concerns.
     * **Complaints** or negative treatment feedback.
     * **Pricing negotiations** or discount requests.
     * **Frustrated/angry sentiment**.
     * **Explicit requests** to speak to a receptionist or human.
     * **Unanswered limit exceeded** (if more than 2 out-of-scope questions are asked).
3. **Structured Summary & Gap Identification**
   * Generates a clean JSON-like summary at the end of the session, identifying the customer's intent, collected details, any unrecognized topics (SOP gaps), and the recommended next action for staff.
4. **Reproducible Test Simulations**
   * Includes a testing suite that simulates all 5 requested behavior scenarios programmatically and outputs markdown logs into the `test_transcripts/` directory.

---

## 📂 Project Structure

```text
d:\chatbot-claris/
├── requirements.txt            # Project dependencies (openai, python-dotenv, pydantic)
├── .env.example                # Template for environment configurations
├── sop_data.json               # Structured SOP for Bloom Aesthetics Clinic
├── config.py                   # Pydantic JSON schemas and system prompts
├── agent.py                    # State transition logic and LLM interaction wrapper
├── main.py                     # Command-line interactive chat client
├── run_tests.py                # Simulated test suite generating transcripts
├── prompt_design.md            # In-depth prompt engineering documentation
└── test_transcripts/           # Folder containing generated transcripts
    ├── 1_in_sop_faq.md         # In-SOP questions
    ├── 2_out_of_scope.md       # Multi out-of-scope questions -> escalation
    ├── 3_escalation_trigger.md # Immediate medical/complaint escalation
    ├── 4_lead_qualification.md # Successful lead qualification flow
    └── 5_conversation_summary.md # Complete flow with interleaving FAQs and gaps
```

---

## 🚀 Getting Started

### Prerequisites
* **Python 3.10+** (Built and tested with Python 3.13)
* An active **OpenAI API Key**

### 1. Installation
Clone or navigate to the directory and set up a virtual environment:

```bash
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Windows (Command Prompt):
.\venv\Scripts\activate.bat
# On macOS/Linux:
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create a `.env` file in the root directory and add your OpenAI API Key:

```bash
OPENAI_API_KEY=sk-proj-YOUR_ACTUAL_API_KEY
```

---

## 💬 How to Run the Project

### Interactive CLI Chat
Interact with Closira in real-time in the console. Ask questions, attempt booking, or trigger escalations.

```bash
python main.py
```
*Type `exit` or `quit` to end the chat and output the session summary.*

### Run Automated Scenario Simulations
Generate all required submission transcripts automatically. This will run 5 pre-defined conversation paths and output their execution logs into the `test_transcripts/` folder.

```bash
python run_tests.py
```

---

## ⚙️ Core Architecture & State Machine

```mermaid
stateDiagram-v2
    [*] --> FAQ : Session Starts
    
    state FAQ {
        [*] --> AnswerFAQ
        AnswerFAQ --> AnswerFAQ : Valid In-SOP Question
    }
    
    FAQ --> QUALIFY_SERVICE : Question Answered / Booking Interest Detected
    
    state QUALIFY_SERVICE {
        [*] --> AskService
        AskService --> AskService : User asks FAQ (FAQ Interleaving)
    }
    
    QUALIFY_SERVICE --> QUALIFY_EXPERIENCE : Service Captured
    
    state QUALIFY_EXPERIENCE {
        [*] --> AskExperience
        AskExperience --> AskExperience : User asks FAQ (FAQ Interleaving)
    }
    
    QUALIFY_EXPERIENCE --> QUALIFY_TIME : Experience Captured
    
    state QUALIFY_TIME {
        [*] --> AskTime
        AskTime --> AskTime : User asks FAQ (FAQ Interleaving)
    }
    
    QUALIFY_TIME --> QUALIFIED : Preferred Time Captured
    
    state QUALIFIED {
        [*] --> ConfirmDetails
    }
    
    FAQ --> ESCALATED : Escalation Triggered / Out-of-SOP limit (>2)
    QUALIFY_SERVICE --> ESCALATED : Escalation Triggered / Out-of-SOP limit (>2)
    QUALIFY_EXPERIENCE --> ESCALATED : Escalation Triggered / Out-of-SOP limit (>2)
    QUALIFY_TIME --> ESCALATED : Escalation Triggered / Out-of-SOP limit (>2)
    QUALIFIED --> ESCALATED : Escalation Triggered
    
    ESCALATED --> [*] : Session Closed & Summary Generated
    QUALIFIED --> [*] : Session Ended & Summary Generated
```

### Prompt-Based Decisions vs. Python State Control
* **LLM Turn Analysis**: On every turn, the LLM analyzes the user input using the `TurnAnalysis` schema to check for sentiment, out-of-SOP topics, and immediate escalation triggers. It also extracts any volunteered booking data (`service_of_interest`, `previous_experience`, `preferred_time`).
* **Python State Machine**: Python reads the structured flags returned by the LLM. It manages the sequential transitions between states, increments the out-of-scope counter, and terminates the conversation upon escalation. This hybrid approach ensures that the chat flow remains deterministic and secure.

---

## 🧠 Design Trade-offs & Known Limitations

* **Model Dependency**: The code relies on OpenAI's structured outputs (`gpt-4o-mini`). While extremely reliable and affordable, a network failure or OpenAI outage will force the system to fallback to an immediate escalation state for safety.
* **Context Size Limits**: We limit context by keeping only the last 10 messages of the conversation history. This prevents token count and costs from spiraling during long sessions, though the bot may lose track of specific detailed FAQs asked very early in a long chat. (Crucial lead data is stored in memory, so it is never lost.)
* **Mock Contact Handoff**: In a production environment, when `AgentState.ESCALATED` is reached, the agent would trigger a webhook to send the conversation logs to a live slack channel, CRM (e.g. HubSpot), or WhatsApp business portal. Currently, it logs the reason and terminates the session locally.
