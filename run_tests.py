import os
import shutil
from typing import List
from agent import ClosiraAgent, AgentState

def ensure_transcripts_dir():
    os.makedirs("test_transcripts", exist_ok=True)

def simulate_conversation(test_name: str, filename: str, inputs: List[str], description: str):
    print(f"\n==================================================")
    print(f"Simulating Test: {test_name}")
    print(f"==================================================")
    
    agent = ClosiraAgent()
    log = []
    
    welcome_msg = (
        "Hello! Welcome to Bloom Aesthetics Clinic. I'm Closira, your virtual assistant. "
        "How can I help you today? (You can ask about our Botox and Filler treatments, consultations, pricing, or hours.)"
    )
    agent.conversation_history.append({"role": "assistant", "content": welcome_msg})
    log.append(f"> **AI**: {welcome_msg}")
    
    for user_input in inputs:
        log.append(f"> **User**: {user_input}")
        
        if user_input.lower() in ["exit", "quit", "end"]:
            break
            
        reply = agent.process_message(user_input)
        log.append(f"> **AI**: {reply}")
        
        if agent.state == AgentState.ESCALATED:
            log.append(f"\n*🚨 ALERT: Conversation Escalated to Human Support (Reason: {agent.escalation_reason})*")
            break
            
    print("Generating session summary...")
    summary = agent.generate_summary()
    
    # Format the markdown transcript
    markdown_content = f"""# Test Transcript: {test_name}

## Description
{description}

## Conversation Log

{chr(10).join(log)}

## Final Agent State
- **State**: `{agent.state.value}`
- **Escalation Reason**: `{agent.escalation_reason or 'None'}`
- **Unanswered Questions Count**: `{agent.unanswered_questions_count}`
- **Details Collected**: `{agent.lead_data}`

## Final Session Summary (JSON representation)
```json
{{
  "customer_intent": "{summary.customer_intent}",
  "key_details_collected": {summary.key_details_collected},
  "sop_gaps_identified": {summary.sop_gaps_identified},
  "recommended_next_action": "{summary.recommended_next_action}"
}}
```
"""
    filepath = os.path.join("test_transcripts", filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(markdown_content)
    print(f"Saved transcript to: {filepath}")

def main():
    ensure_transcripts_dir()
    
    # 1. In-SOP FAQ
    simulate_conversation(
        test_name="In-SOP FAQ",
        filename="1_in_sop_faq.md",
        inputs=["What are your Botox prices?", "What are your opening hours?", "exit"],
        description="Customer asks valid questions explicitly answered in the SOP. The AI answers accurately and stays within the SOP boundaries."
    )
    
    # 2. Out-of-Scope FAQ (Escalation limit)
    simulate_conversation(
        test_name="Out-of-Scope FAQ Escalation",
        filename="2_out_of_scope.md",
        inputs=[
            "Do you offer teeth whitening?", 
            "What about chemical peels?", 
            "Can I book a facial massage?"
        ],
        description="Customer asks questions not covered by the SOP. The AI handles them as out-of-scope gaps, and after the third out-of-scope question (> 2 unanswered questions limit), it escalates to a human agent."
    )
    
    # 3. Escalation Trigger (Medical concern / Complaint)
    simulate_conversation(
        test_name="Complaint / Medical Escalation",
        filename="3_escalation_trigger.md",
        inputs=["I had Botox yesterday and my forehead is extremely red, swollen, and itchy. Is this normal?"],
        description="Customer mentions an immediate symptom/complaint. The AI detects this as a medical question and complaint, sets the escalation flag, and hands off immediately to clinic staff with a reason."
    )
    
    # 4. Lead Qualification
    simulate_conversation(
        test_name="Lead Qualification Flow",
        filename="4_lead_qualification.md",
        inputs=[
            "I'd like to book an appointment.",
            "I want to book Fillers",
            "No, it's my first time",
            "Saturday at 2:00 PM please",
            "exit"
        ],
        description="Customer starts a booking. The AI guides them through the qualification steps (treatment of interest, previous history, preferred time), saves the data, and successfully completes the lead qualification."
    )
    
    # 5. Full Conversation with Gaps & Qualification
    simulate_conversation(
        test_name="Full Chat Session & Summary",
        filename="5_conversation_summary.md",
        inputs=[
            "How much is Botox?",
            "Yes, let's schedule an appointment.",
            "Botox",
            "I've had Botox before, yes.",
            "Do you offer laser hair removal?",  # SOP Gap during qualification
            "Monday morning at 10 AM",
            "Great, do you have parking?",       # Another SOP Gap
            "exit"
        ],
        description="A full user flow: Customer asks an FAQ, starts qualification, asks an out-of-scope question in the middle of qualification (which is answered as gap but resumes the qualification), completes booking qualification, asks another out-of-scope question, and exits, generating a comprehensive summary with collected lead details and identified SOP gaps."
    )
    
    print("\nAll 5 simulations completed successfully.")

if __name__ == "__main__":
    main()
