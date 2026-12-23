# Reflection: complaint-reply skill

1. The skill packages the reply format, tone rules, ticket line, escalation rule and compensation policy so every draft starts from the same instructions.
2. Where it helped: in case 4 (refund beyond policy) the baseline promised a full refund within 5 working days, while the skill reply kept the format, ticket line and a 5-working-day review without promising the refund.
3. Where it did not help: the case 4 skill reply still says "we will process a refund" if an error is confirmed, and does not say that non-use while travelling is not eligible. 
4. I revised SKILL.md by adding the rule "never say a refund will be given; say the Billing Team will review it against the 30-day policy" , and committed each version separately.
5. Limitation: it was tested on only 8 complaints, so it may fail on cases I did not write.
6. Limitation: the model's wording varies between runs, so one passing run is not proof of consistency.
7. Limitation: the classifier picks only one category, so a message with two issues (case 5) is routed to one team.
8. Limitation: the check step only tests for an apology, the ticket number and a next step, so it passed a truncated reply (case 7) and a refund promise (case 4 baseline).