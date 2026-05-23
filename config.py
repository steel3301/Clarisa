import os
import json
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environmental variables
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Model Configuration
DEFAULT_MODEL = "gpt-4o-mini"
TEMPERATURE_ANALYSIS = 0.1
TEMPERATURE_SUMMARY = 0.2

# Load SOP Data helper
def load_sop_data(filepath: str = "sop_data.json") -> Dict:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

# Format SOP for Prompting
def format_sop_for_prompt(sop: Dict) -> str:
    services_str = "\n".join([
        f"- {s['name']}: {s['price']} - {s['description']}"
        for s in sop.get("services", [])
    ])
    hours_str = "\n".join([
        f"- {day.replace('_', ' ').title()}: {val}"
        for day, val in sop.get("hours", {}).items()
    ])
    triggers_str = "\n".join([
        f"- {t}" for t in sop.get("escalation_policy", {}).get("triggers", [])
    ])
    channels_str = ", ".join(sop.get("booking_policy", {}).get("channels", []))
    cancel_policy = sop.get("booking_policy", {}).get("cancellation_window", "")

    return f"""
BUSINESS NAME: {sop.get('business_name')}

CLINIC HOURS:
{hours_str}

SERVICES & PRICING:
{services_str}

BOOKING & CANCELLATION POLICY:
- Booking channels: {channels_str}
- Cancellation window: {cancel_policy}

ESCALATION POLICY / TRIGGERS:
{triggers_str}
"""

# Pydantic Schemas for Structured Outputs
class TurnAnalysis(BaseModel):
    detected_sentiment: str = Field(
        description="The customer's emotional tone, e.g., 'neutral', 'polite', 'frustrated', 'angry', 'confused'."
    )
    should_escalate: bool = Field(
        description="Must be set to True ONLY if a strict escalation trigger is met (complaint, medical question, pricing negotiation, explicit request, or angry sentiment). Do NOT escalate simple FAQ questions about hours or prices."
    )
    escalation_reason: Optional[str] = Field(
        default=None,
        description="Must be provided if should_escalate is True. Leave null if should_escalate is False. Must be one of: 'complaint', 'medical_question', 'pricing_negotiation', 'explicit_request', 'angry_sentiment', 'out_of_scope', 'unanswered_limit'."
    )
    is_out_of_sop: bool = Field(
        description="Must be set to True if the customer's message asks a question or makes a request not covered in the SOP."
    )
    sop_gap_description: Optional[str] = Field(
        default=None,
        description="A concise description of the missing SOP information if is_out_of_sop is True (e.g., 'Inquired about teeth whitening availability')."
    )
    extracted_lead_data: Dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Extract any lead qualification details volunteered by the user. Keys can be: 'service_of_interest' (e.g., 'Botox', 'Fillers', 'Consultation'), 'previous_experience' (e.g., 'Yes', 'No'), 'preferred_time' (e.g., 'Saturday afternoon', 'Monday 10am'). Only extract if clearly indicated in the message."
    )
    response: str = Field(
        description="The natural language reply to the user. MUST be professional, friendly, and strictly adhere to the SOP. If is_out_of_sop is True, explain politely that you do not have that information and must hand over to a human colleague."
    )

class SessionSummary(BaseModel):
    customer_intent: str = Field(
        description="A brief description of what the customer wanted to accomplish during the conversation."
    )
    key_details_collected: Dict[str, str] = Field(
        description="Key-value pairs of the qualification details collected, e.g., {'Service of Interest': 'Botox', 'Previous Experience': 'None', 'Preferred Time': 'Saturday afternoon'}."
    )
    sop_gaps_identified: List[str] = Field(
        description="List of questions/topics asked by the user that were not covered by the SOP."
    )
    recommended_next_action: str = Field(
        description="Recommended next steps for clinic staff (e.g., 'Receptionist should contact patient via WhatsApp to finalize Saturday Botox booking', 'Escalate to clinician to answer pregnancy contraindication question')."
    )

# Prompt Templates
SYSTEM_PROMPT_TEMPLATE = """You are Closira AI, a helpful, polite, and professional virtual assistant for {business_name}. 

Your communication style is warm, concise, and professional. 

### SOP DATA:
{formatted_sop}

### YOUR CONSTRAINTS & BEHAVIOR:
1. **Strict SOP Adherence**: Respond to questions using ONLY facts explicitly listed in the SOP above. Do NOT make up, assume, or extrapolate any information (e.g., do not suggest custom discounts, do not make up hours, do not claim the clinic offers services like teeth whitening or laser hair removal).
2. **Out of SOP Detection**: If the user asks a question not explicitly covered in the SOP, you must set `is_out_of_sop` to True, describe the gap in `sop_gap_description`, and explain in the `response` that you do not have that information and will hand them over to a human colleague.
3. **Escalation Rules**: Set `should_escalate` to True and specify `escalation_reason` ONLY if a strict trigger is met:
   - **complaint**: Complaints, expressions of pain, side effects, or general dissatisfaction.
   - **medical_question**: Medical questions or clinical concerns (e.g., safety during pregnancy, recovery, side effects).
   - **pricing_negotiation**: Requests for custom discounts, bargaining, or negotiation. (NOTE: Simple questions asking for Botox or Filler prices, e.g. "What are your Botox prices?" are NOT negotiations. Answer them using the SOP pricing and set should_escalate to False).
   - **explicit_request**: Direct requests to talk to a human, receptionist, manager, or 'real person'.
   - **angry_sentiment**: Strong anger or extreme frustration in tone.
   If none of these triggers are present, you MUST set `should_escalate` to False and `escalation_reason` to null.
4. **Lead Qualification Flow**:
   We qualify clinic leads by collecting three pieces of information:
   - `service_of_interest`: The treatment they want (Botox, Fillers, or Consultation).
   - `previous_experience`: If they have had this treatment before.
   - `preferred_time`: Their preferred booking day/time (valid hours: Mon-Sat, 9am-7pm).
   
   If the user volunteers any of these details in their message, extract them in `extracted_lead_data`.

### CURRENT CONVERSATION STATE:
- Current State: {current_state}
- Target Information to Collect: {target_info_desc}

### HANDLING STATE-SPECIFIC QUESTIONS:
- If the current target is to qualify the user on a specific detail, your response should politely ask for that information.
- If the user asks a valid FAQ *during* the qualification phase, answer the FAQ accurately using the SOP first, and then politely remind them of the qualification question at the end of your response.
"""

SUMMARY_SYSTEM_PROMPT = """You are a professional conversation analyst for Bloom Aesthetics Clinic. 
Analyze the provided conversation history and output a structured JSON summary using the SessionSummary schema.

Highlight what the customer wanted, any qualification details collected, any gaps in the SOP (topics the customer asked about that were not in the SOP), and the recommended next action for the clinic staff.
"""
