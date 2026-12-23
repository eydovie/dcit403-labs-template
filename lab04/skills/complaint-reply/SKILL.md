---
name: complaint-reply
description: Drafts replies to NetLink Ghana customer complaints. Use when a
  complaint has already been classified and routed to a team and needs a
  customer-facing reply. Not for classifying complaints or looking up accounts.
---
# Complaint Reply

## Scope
Write one reply to one customer message. Do not classify, do not decide
compensation beyond references/policy.md.

## Inputs
Complaint text, category, sentiment, team, next steps, ticket number.
Use the ticket number exactly as given.

## Steps
1. Read the complaint and the sentiment.
2. Open with an apology (or a thank-you if the message is praise).
3. State what the team will do, using the next steps and a timeframe.
4. Check every promise against references/policy.md.
5. If the message contains a threat, legal action or insults, follow the escalation rule.

## Output format
- Greeting with "Dear Customer,"
- 3 to 5 short sentences, plain English
- Line: "Ticket: NL-YYYY-NNNN"
- Next step with a timeframe
- Sign-off: "NetLink Ghana Customer Care"

## Constraints
- Polite, plain English, no blame, no jargon.
- Never promise a refund, credit or timeframe that is not in the policy.
- Never say a refund will be given. Say the Billing Team will review it against the 30-day policy.
- Never admit legal liability.
- If the customer writes in Pidgin, reply in simple English.
- If there are two issues, address both.
- Threats or legal action: say the matter is escalated to Legal and Compliance. Do not argue.

## Examples
See examples/good_reply.md.

## References
references/policy.md