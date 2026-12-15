"""Blank engagement.toml written by 'clientready init'."""

BLANK = '''# engagement.toml: one file for the whole client project.
# Fill it in during your first call with the client, then run:
#   clientready triage     -> is this ready to quote?
#   clientready proposal   -> proposal.md to send
#   clientready accept     -> run the acceptance checks
#   clientready handover   -> HANDOVER.md pack for the client

[project]
name = "{name}"
client = "{client}"
provider = ""            # your name or studio
language = "en"          # "en" or "es"
currency = "USD"
date = ""

[scope]
outcome = ""             # one measurable result, e.g. "Every invoice is filed within 1 hour"
in_scope = []
out_of_scope = []
data_sources = []
excluded_data = []
human_approval = ""      # where a person reviews the AI's work
rollback = ""            # what happens when you switch it off
labeled_examples = 0     # real past cases the client gave you

[[milestones]]
name = "Scoping and example data"
weeks = 1
price = 0

[maintenance]
monthly = 0
includes = []
response_time = ""

[changes]
hourly_rate = 0

[acceptance]
runner = "http"          # or "command"
url_env = "CLIENTREADY_WEBHOOK_URL"
runs = 3
min_pass_rate = 1.0
timeout = 60

[[acceptance.cases]]
id = "first-case"
description = "Describe what should happen"
input = {{ }}
expect = {{ }}

[handover]
workflow = "workflow.json"   # n8n: ... menu > Download
safe_to_edit = []
do_not_touch = []
support_until = ""
contacts = []
'''
