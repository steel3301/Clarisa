# Test Transcript: Full Chat Session & Summary

## Description
A full user flow: Customer asks an FAQ, starts qualification, asks an out-of-scope question in the middle of qualification (which is answered as gap but resumes the qualification), completes booking qualification, asks another out-of-scope question, and exits, generating a comprehensive summary with collected lead details and identified SOP gaps.

## Conversation Log

> **AI**: Hello! Welcome to Bloom Aesthetics Clinic. I'm Closira, your virtual assistant. How can I help you today? (You can ask about our Botox and Filler treatments, consultations, pricing, or hours.)
> **User**: How much is Botox?
> **AI**: Our Botox treatments typically range from £200 to £300, depending on the area and the number of units required. We offer a range of anti-wrinkle injections to relax muscles and smooth lines.

*🚨 ALERT: Conversation Escalated to Human Support (Reason: None)*

## Final Agent State
- **State**: `ESCALATED`
- **Escalation Reason**: `None`
- **Unanswered Questions Count**: `0`
- **Details Collected**: `{'service_of_interest': None, 'previous_experience': None, 'preferred_time': None}`

## Final Session Summary (JSON representation)
```json
{
  "customer_intent": "request_pricing",
  "key_details_collected": {'service': 'Botox', 'price_range': '£200 - £300', 'variations': 'Anti-wrinkle injections'},
  "sop_gaps_identified": [],
  "recommended_next_action": "Provide a more detailed breakdown of the Botox pricing, including potential additional costs (e.g., for specific areas or units). Offer a link to a pricing guide or a consultation to discuss specific needs."
}
```
