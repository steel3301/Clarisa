# Test Transcript: Out-of-Scope FAQ Escalation

## Description
Customer asks questions not covered by the SOP. The AI handles them as out-of-scope gaps, and after the third out-of-scope question (> 2 unanswered questions limit), it escalates to a human agent.

## Conversation Log

> **AI**: Hello! Welcome to Bloom Aesthetics Clinic. I'm Closira, your virtual assistant. How can I help you today? (You can ask about our Botox and Filler treatments, consultations, pricing, or hours.)
> **User**: Do you offer teeth whitening?
> **AI**: We do not offer teeth whitening services at Bloom Aesthetics Clinic. Our services focus on aesthetic treatments like Botox, Fillers, and consultations.
> **User**: What about chemical peels?
> **AI**: We do not offer chemical peels at Bloom Aesthetics Clinic. Our services focus on aesthetic treatments like Botox, Fillers, and consultations.
> **User**: Can I book a facial massage?
> **AI**: I understand you're inquiring about facial massage.  Currently, we don't offer that service at Bloom Aesthetics Clinic.  Would you like to explore other options, such as Botox, Fillers, or consultations?

## Final Agent State
- **State**: `QUALIFY_SERVICE`
- **Escalation Reason**: `None`
- **Unanswered Questions Count**: `0`
- **Details Collected**: `{'service_of_interest': None, 'previous_experience': None, 'preferred_time': None}`

## Final Session Summary (JSON representation)
```json
{
  "customer_intent": "request_facial_massage",
  "key_details_collected": {'service_of_interest': 'facial massage', 'previous_experience': 'None', 'preferred_time': 'None'},
  "sop_gaps_identified": [],
  "recommended_next_action": "politely acknowledge request, offer alternative options (Botox, Fillers, consultations) and inquire about the user's desired outcome to better understand their needs. Suggest a consultation to explore further options."
}
```
