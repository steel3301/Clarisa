import sys
import os
from agent import ClosiraAgent, AgentState

# Simple ANSI escape codes for terminal coloring
COLOR_GREEN = "\033[92m"
COLOR_BLUE = "\033[94m"
COLOR_YELLOW = "\033[93m"
COLOR_RED = "\033[91m"
COLOR_BOLD = "\033[1m"
COLOR_RESET = "\033[0m"

def print_colored(text: str, color: str, bold: bool = False):
    prefix = COLOR_BOLD if bold else ""
    print(f"{prefix}{color}{text}{COLOR_RESET}")

def main():
    print_colored("==================================================", COLOR_BLUE, bold=True)
    print_colored("         CLOSIRA AI AGENT - SUPPORT SYSTEM        ", COLOR_BLUE, bold=True)
    print_colored("         Client: Bloom Aesthetics Clinic          ", COLOR_BLUE, bold=True)
    print_colored("==================================================\n", COLOR_BLUE, bold=True)

    agent = ClosiraAgent()

    # Initial Welcome
    welcome_msg = (
        "Hello! Welcome to Bloom Aesthetics Clinic. I'm Closira, your virtual assistant. "
        "How can I help you today? (You can ask about our Botox and Filler treatments, consultations, pricing, or hours.)"
    )
    agent.conversation_history.append({"role": "assistant", "content": welcome_msg})
    
    print_colored("AI: ", COLOR_GREEN, bold=True)
    print(welcome_msg)
    print()

    # Chat loop
    while True:
        try:
            user_input = input(f"{COLOR_BOLD}{COLOR_BLUE}You: {COLOR_RESET}").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n")
            user_input = "exit"

        if not user_input:
            continue

        if user_input.lower() in ["exit", "quit", "end", "stop"]:
            print_colored("\nEnding session and generating summary...", COLOR_YELLOW)
            break

        # Process message
        reply = agent.process_message(user_input)
        
        # Display AI Response
        print_colored("\nAI: ", COLOR_GREEN, bold=True)
        print(reply)
        print()

        # If conversation has escalated, break and show summary
        if agent.state == AgentState.ESCALATED:
            print_colored("--------------------------------------------------", COLOR_RED)
            print_colored(f"🚨 ALERT: Conversation Escalated to Human Support (Reason: {agent.escalation_reason})", COLOR_RED, bold=True)
            print_colored("--------------------------------------------------\n", COLOR_RED)
            break

    # Summary Generation
    print_colored("Generating structured session summary...", COLOR_BLUE)
    summary = agent.generate_summary()
    
    print_colored("\n================ SESSION SUMMARY ================", COLOR_YELLOW, bold=True)
    print_colored(f"Customer Intent: ", COLOR_YELLOW, bold=True)
    print(summary.customer_intent)
    
    print_colored(f"\nDetails Collected: ", COLOR_YELLOW, bold=True)
    for k, v in summary.key_details_collected.items():
         print(f" - {k}: {v or 'Not provided'}")
         
    print_colored(f"\nSOP Gaps Identified: ", COLOR_YELLOW, bold=True)
    if summary.sop_gaps_identified:
        for gap in summary.sop_gaps_identified:
            print(f" - {gap}")
    else:
        print(" - None")
        
    print_colored(f"\nRecommended Next Action: ", COLOR_YELLOW, bold=True)
    print_colored(summary.recommended_next_action, COLOR_GREEN, bold=True)
    print_colored("=================================================\n", COLOR_YELLOW, bold=True)
    
    print_colored("Thank you for using Closira. Goodbye!", COLOR_BLUE)

if __name__ == "__main__":
    main()
