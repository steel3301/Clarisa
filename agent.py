import os
import json
import urllib.request
import urllib.error
from typing import Dict, List, Optional
from pydantic import BaseModel
from config import (
    DEFAULT_MODEL,
    TEMPERATURE_ANALYSIS,
    TEMPERATURE_SUMMARY,
    TurnAnalysis,
    SessionSummary,
    SYSTEM_PROMPT_TEMPLATE,
    SUMMARY_SYSTEM_PROMPT,
    load_sop_data,
    format_sop_for_prompt
)
from enum import Enum

class AgentState(Enum):
    FAQ = "FAQ"
    QUALIFY_SERVICE = "QUALIFY_SERVICE"
    QUALIFY_EXPERIENCE = "QUALIFY_EXPERIENCE"
    QUALIFY_TIME = "QUALIFY_TIME"
    QUALIFIED = "QUALIFIED"
    ESCALATED = "ESCALATED"

# State display information
STATE_INFO = {
    AgentState.FAQ: {
        "description": "FAQ Answering phase. Answering clinic questions using SOP.",
        "target": "service_of_interest",
        "target_desc": "Nothing specific. Answer the customer's question and politely ask if they would like to book a treatment or consultation."
    },
    AgentState.QUALIFY_SERVICE: {
        "description": "Lead Qualification: Asking what treatment they are interested in.",
        "target": "service_of_interest",
        "target_desc": "Ask what treatment or service they want to book. (We offer Botox from £200, Fillers from £250, and free Consultations)."
    },
    AgentState.QUALIFY_EXPERIENCE: {
        "description": "Lead Qualification: Asking if they have had this treatment before.",
        "target": "previous_experience",
        "target_desc": "Ask if they have had this treatment before (yes/no/first time)."
    },
    AgentState.QUALIFY_TIME: {
        "description": "Lead Qualification: Asking for their preferred day/time.",
        "target": "preferred_time",
        "target_desc": "Ask for their preferred appointment day and time (remind them clinic hours are Mon-Sat, 9am-7pm)."
    },
    AgentState.QUALIFIED: {
        "description": "Lead qualification complete. Answering further questions if any.",
        "target": "none",
        "target_desc": "Confirm all collected details and ask if they have any other questions."
    },
    AgentState.ESCALATED: {
        "description": "Escalated to human agent.",
        "target": "none",
        "target_desc": "Do not collect further data. Explain that they are handed over."
    }
}

class ClosiraAgent:
    def __init__(self, sop_path: str = "sop_data.json"):
        self.sop = load_sop_data(sop_path)
        self.formatted_sop = format_sop_for_prompt(self.sop)
        
        self.state = AgentState.FAQ
        self.conversation_history: List[Dict[str, str]] = []
        self.lead_data: Dict[str, Optional[str]] = {
            "service_of_interest": None,
            "previous_experience": None,
            "preferred_time": None
        }
        self.unanswered_questions_count = 0
        self.sop_gaps: List[str] = []
        self.escalation_reason: Optional[str] = None
        
        # Setup OpenAI client only if API key is set
        self.openai_client = None
        if os.getenv("OPENAI_API_KEY"):
            try:
                from openai import OpenAI
                self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            except ImportError:
                print("Warning: openai package not installed. Cannot use OpenAI API directly.")

    def get_system_prompt(self) -> str:
        state_meta = STATE_INFO[self.state]
        return SYSTEM_PROMPT_TEMPLATE.format(
            business_name=self.sop.get("business_name", "Bloom Aesthetics Clinic"),
            formatted_sop=self.formatted_sop,
            current_state=state_meta["description"],
            target_info_desc=state_meta["target_desc"]
        )

    def _call_llm(self, messages: List[Dict[str, str]], response_schema):
        """Unified LLM call supporting OpenAI -> OpenRouter -> Local Ollama fallback."""
        openai_key = os.getenv("OPENAI_API_KEY")
        openrouter_key = os.getenv("OPENROUTER_API_KEY")
        
        # 1. Try OpenAI if API key is present
        if openai_key and self.openai_client:
            try:
                print(" [LLM] Routing to OpenAI (gpt-4o-mini)...")
                completion = self.openai_client.beta.chat.completions.parse(
                    model=DEFAULT_MODEL,
                    messages=messages,
                    response_format=response_schema,
                    temperature=TEMPERATURE_ANALYSIS
                )
                return completion.choices[0].message.parsed
            except Exception as e:
                print(f" [LLM] OpenAI call failed: {e}. Falling back...")

        # 2. Try OpenRouter if key is present
        if openrouter_key:
            try:
                print(" [LLM] Routing to OpenRouter (meta-llama/llama-3.3-70b-instruct:free)...")
                url = "https://openrouter.ai/api/v1/chat/completions"
                schema = response_schema.model_json_schema()
                data = {
                    "model": "meta-llama/llama-3.3-70b-instruct:free",
                    "messages": messages,
                    "temperature": TEMPERATURE_ANALYSIS,
                    "response_format": {
                        "type": "json_object",
                        "schema": schema
                    }
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(data).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {openrouter_key}",
                        "HTTP-Referer": "https://github.com/closira/chatbot-claris",
                        "X-Title": "Closira AI"
                    }
                )
                with urllib.request.urlopen(req, timeout=30) as response:
                    res = json.loads(response.read().decode("utf-8"))
                    content = res["choices"][0]["message"]["content"]
                    return response_schema.model_validate_json(content)
            except Exception as e:
                print(f" [LLM] OpenRouter call failed: {e}. Falling back to local Ollama...")

        # 3. Fallback to Local Ollama
        try:
            print(" [LLM] Routing to Local Ollama (gemma3:1b)...")
            url = "http://localhost:11434/api/chat"
            schema = response_schema.model_json_schema()
            data = {
                "model": "gemma3:1b",
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": TEMPERATURE_ANALYSIS
                },
                "format": schema
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=60) as response:
                res = json.loads(response.read().decode("utf-8"))
                content = res["message"]["content"]
                return response_schema.model_validate_json(content)
        except Exception as e:
            print(f" [LLM] Local Ollama call failed: {e}")
            raise RuntimeError(
                "LLM execution failed. Ensure local Ollama is running with 'gemma3:1b' model installed, "
                "or set a valid OPENAI_API_KEY or OPENROUTER_API_KEY environment variable."
            ) from e

    def process_message(self, user_input: str) -> str:
        """Processes a single turn of conversation, returning the agent's response."""
        # 1. Store user message in history
        self.conversation_history.append({"role": "user", "content": user_input})
        
        # 2. Check if already escalated
        if self.state == AgentState.ESCALATED:
            response_msg = "This conversation has been escalated to a human agent. They will contact you shortly."
            self.conversation_history.append({"role": "assistant", "content": response_msg})
            return response_msg

        # 3. Call LLM to analyze the message and generate response
        system_prompt = self.get_system_prompt()
        
        # Format messages for the API call (limit history to last 10 messages for efficiency)
        api_messages = [{"role": "system", "content": system_prompt}]
        for msg in self.conversation_history[-10:]:
            api_messages.append({"role": msg["role"], "content": msg["content"]})
            
        try:
            analysis: TurnAnalysis = self._call_llm(api_messages, TurnAnalysis)
        except Exception as e:
            # Safe fallback if API fails or parsing fails
            print(f"Error calling LLM: {e}")
            self.state = AgentState.ESCALATED
            self.escalation_reason = "system_error"
            fallback = "I apologize, but I am experiencing some difficulties. Let me connect you directly to a human support agent who can help."
            self.conversation_history.append({"role": "assistant", "content": fallback})
            return fallback

        # 4. Handle analysis outputs (Log evaluation details for transparency)
        print(f"\n[Agent Logic - State: {self.state.value}]")
        print(f" - Detected Sentiment: {analysis.detected_sentiment}")
        print(f" - Out of SOP? {analysis.is_out_of_sop}")
        print(f" - Should Escalate? {analysis.should_escalate} (Reason: {analysis.escalation_reason})")
        print(f" - Extracted Data: {analysis.extracted_lead_data}")

        # Check for immediate escalation
        if analysis.should_escalate:
            # Guard: small models might hallucinate escalation without a reason,
            # or fail to supply it. We only escalate if a valid reason is present.
            valid_reasons = ["complaint", "medical_question", "pricing_negotiation", "explicit_request", "angry_sentiment", "out_of_scope", "unanswered_limit"]
            if not analysis.escalation_reason or analysis.escalation_reason.lower() not in valid_reasons:
                print(f" - Guard: Overriding should_escalate because escalation_reason '{analysis.escalation_reason}' is invalid or missing.")
                analysis.should_escalate = False
                analysis.is_out_of_sop = False  # Clear out-of-sop as well
            else:
                self.state = AgentState.ESCALATED
                self.escalation_reason = analysis.escalation_reason
                
                response = analysis.response
                self.conversation_history.append({"role": "assistant", "content": response})
                return response

        # Check for out-of-SOP queries
        if analysis.is_out_of_sop:
            # Guard: small models might set is_out_of_sop to True for normal greetings or replies.
            # We only count it if a clear, non-empty gap description is provided.
            if not analysis.sop_gap_description or analysis.sop_gap_description.strip() == "":
                print(" - Guard: Overriding is_out_of_sop because sop_gap_description is empty.")
                analysis.is_out_of_sop = False
            else:
                self.unanswered_questions_count += 1
                self.sop_gaps.append(analysis.sop_gap_description)
                print(f" - Unanswered questions count: {self.unanswered_questions_count}/2")
                
                # If unanswered questions exceed limit of 2, escalate
                if self.unanswered_questions_count > 2:
                    self.state = AgentState.ESCALATED
                    self.escalation_reason = "unanswered_limit"
                    escalation_msg = (
                        "I apologize, but that is the third question I cannot answer based on our guidelines. "
                        "I am handing you over to a clinic receptionist who can assist you further."
                    )
                    self.conversation_history.append({"role": "assistant", "content": escalation_msg})
                    return escalation_msg
            
            # Otherwise, return the LLM's explanation of out-of-sop
            self.conversation_history.append({"role": "assistant", "content": analysis.response})
            return analysis.response

        # Update lead qualification data if present
        for key in ["service_of_interest", "previous_experience", "preferred_time"]:
            val = analysis.extracted_lead_data.get(key)
            if val:
                self.lead_data[key] = val
                print(f" - Updated lead_data[{key}]: {val}")

        # 5. Manage state transitions
        old_state = self.state
        if self.state == AgentState.FAQ:
            # Transition to qualification once the user gets a reply or shows booking interest
            # Or if they volunteered any lead details
            if any(self.lead_data.values()) or len(self.conversation_history) >= 2:
                self.state = AgentState.QUALIFY_SERVICE
        
        # If in qualification states, check if we need to progress
        if self.state == AgentState.QUALIFY_SERVICE and self.lead_data["service_of_interest"]:
            self.state = AgentState.QUALIFY_EXPERIENCE
            
        if self.state == AgentState.QUALIFY_EXPERIENCE and self.lead_data["previous_experience"]:
            self.state = AgentState.QUALIFY_TIME
            
        if self.state == AgentState.QUALIFY_TIME and self.lead_data["preferred_time"]:
            self.state = AgentState.QUALIFIED

        if self.state != old_state:
            print(f" - State Transition: {old_state.value} -> {self.state.value}")

        self.conversation_history.append({"role": "assistant", "content": analysis.response})
        return analysis.response

    def generate_summary(self) -> SessionSummary:
        """Generates a structured session summary at the end of the session."""
        history_text = "\n".join([
            f"{m['role'].upper()}: {m['content']}"
            for m in self.conversation_history
        ])
        
        api_messages = [
            {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
            {"role": "user", "content": f"Lead Data: {self.lead_data}\nSOP Gaps: {self.sop_gaps}\n\nHistory:\n{history_text}"}
        ]
        
        try:
            return self._call_llm(api_messages, SessionSummary)
        except Exception as e:
            print(f"Error generating session summary: {e}")
            # Fallback summary
            return SessionSummary(
                customer_intent="Customer interacted with clinic bot.",
                key_details_collected={k: str(v) if v else "Not collected" for k, v in self.lead_data.items()},
                sop_gaps_identified=self.sop_gaps,
                recommended_next_action="Staff should review conversation history."
            )
