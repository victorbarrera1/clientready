"""Stand-in for the real n8n workflow, so the example runs offline and free.

It reads one lead as JSON on stdin and prints what the workflow would answer.
A real project points [acceptance] at the n8n webhook instead.
"""

import json
import sys

lead = json.load(sys.stdin)
text = lead.get("message", "").lower()

if any(word in text for word in ("#1", "seo", "promo", "!!")):
    label = "cold"
elif any(word in text for word in ("book", "pain", "tomorrow", "today", "thursday", "appointment")):
    label = "hot"
else:
    label = "warm"

answer = {"label": label, "draft_created": label == "hot"}
if label == "hot":
    first = lead.get("name", "there").split()[0]
    answer["draft"] = f"Hi {first}, thanks for writing to Sonrisa Dental. We can see you soon: what time suits you?"
print(json.dumps(answer, ensure_ascii=False))
