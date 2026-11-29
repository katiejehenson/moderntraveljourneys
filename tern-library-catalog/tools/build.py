import json, re, html
from data import W, E, F, FORM_USED, FOLDERS

H = html.escape
STAGES = ["Lead | New Client","Lead | Existing Client","Planning","Booked","Prep to Travel (-30 days)","Traveling","Traveled","Cancelled","Archived"]
SUBS = {}
NCOL = len(STAGES)
LEADCOL = {"123130":1,"123986":2}

def auto_stage(w, a):
    _, _, _, tr, ts, d, days, act, det, *_ = a
    if tr == "Trip Created": return LEADCOL.get(w["id"], 2)
    if tr == "Automation Added":
        if w["id"] in LEADCOL: return LEADCOL[w["id"]]
        return 3 if w["id"] == "129573" else 4
    if tr == "Trip Status Changes": return {"Planning":3,"Booked":4}.get(ts, 1)
    if tr == "Client Approves Trip": return 3
    if tr in ("Client Authorizes Payments","Payment Due","Final Payment Due"): return 4
    if tr == "Trip Starts": return (5 if (days is None or days <= 30) else 4) if d == "before" else 6
    if tr == "Trip Ends": return 9 if (act == "update" and det == "Archived") else 7
    return 4

def auto_time(a):
    _, _, _, tr, ts, d, days, *_ = a
    if tr == "Trip Starts":
        if days is None: return "T-? (not set)"
        return f"T-{days}" if d == "before" else ("Trip start" if days == 0 else f"Start +{days}d")
    if tr == "Trip Ends": return "Trip end" if days == 0 else f"End +{days}d"
    if tr == "Payment Due": return f"Due -{days}d" if d == "before" else f"Due +{days}d"
    if tr == "Final Payment Due": return f"Final pmt -{days}d"
    if tr == "Trip Status Changes": return f"→ {ts}" + ("" if d == "immediately" else f" +{days}d")
    if tr == "Automation Added": return "On apply" if d == "immediately" else f"Applied +{days}d"
    if tr == "Trip Created": return f"Created +{days}d"
    if tr == "Client Approves Trip": return "On approval"
    if tr == "Client Authorizes Payments": return "On authorization"
    return tr

def trig_text(a):
    _, _, _, tr, ts, d, days, *_ = a
    if d == "immediately" or days == 0 and tr not in ("Trip Starts","Trip Ends"): base = f"{tr} (immediately)"
    elif days is None: base = f"{tr} – days not set"
    else: base = f"{days} day{'s' if days!=1 else ''} {'before' if d=='before' else 'after'} {tr}"
    if ts: base = base.replace("Trip Status Changes", f"Trip Status changes to {ts}")
    if tr == "Trip Starts" and days == 0: base = "Trip Starts (same day)"
    if tr == "Trip Ends" and days == 0: base = "Trip Ends (same day)"
    return base

def task_stage(w, t):
    _, title, days, anchor = t
    if anchor == "start": return 5 if days <= 30 else 4
    if anchor == "end": return 7
    if anchor == "none": return 4
    if w["id"] in LEADCOL: return LEADCOL[w["id"]]
    if w["id"] == "119382": return 3
    return 4

def task_time(w, t):
    _, _, days, anchor = t
    if anchor == "start": return f"T-{days}"
    if anchor == "end": return f"End +{days}d"
    if anchor == "none": return "No due date"
    return "On apply" if days == 0 else f"Applied +{days}d"

def task_due_text(t):
    _, _, days, anchor = t
    if anchor == "none": return "No due date set"
    if anchor == "start": return f"{days} days before Trip Starts"
    if anchor == "end": return f"{days} days after Trip Ends"
    return "Same day the Workflow is applied" if days == 0 else f"{days} day{'s' if days!=1 else ''} after Task creation"

def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower())

# ---------- email templates: purpose + stage ----------
P = {
 1:("Reply to a new inquiry and send the Client Inquiry Form",1),2:("Follow up if the inquiry form isn't returned",1),
 3:("Thank them for the inquiry and invite them to book an intake call",1),4:("Nudge to book the intake call",1),
 5:("Recap of the intake call with next steps",2),7:("Send the first proposal for review",3),8:("First proposal follow-up",3),
 9:("Second proposal follow-up",3),10:("Final follow-up and close the file",3),11:("Send a revised proposal",3),
 12:("Proposal approved – booking next steps (new client)",4),13:("Proposal approved – booking next steps (repeat client)",4),
 14:("Invoice ready to review and authorize",4),15:("Booking confirmation",4),16:("90-day check-in with itinerary requests form",5),
 17:("Pre-trip inspiration email",5),18:("Final balance coming due",4),19:("Past-due payment notice",4),
 21:("45-day profile and passport update",5),22:("Final documents and wrap-up",5),23:("Flight check-in reminder (24 hours out)",5),
 24:("Arrival-day check-in",6),25:("Welcome home with survey",7),26:("6-month wish-list touchpoint",7),
 27:("Cancellation request with form",0),28:("Itinerary change request with form",0),29:("Cancellation processed",0),
 30:("Itinerary change confirmed",0),31:("Thank a client for a referral",8),32:("Passport expiring soon",8),
 33:("Flight change notice with authorization form",0),34:("Request flight details",5),35:("Birthday greeting",8),36:("Anniversary greeting",8),
 37:("Heads-up about upcoming time out of office",0),38:("Out-of-office auto-response",0),39:("Thank-you for a positive review",7),
 40:("Response to critical feedback",7),41:("Travel insurance introduction",4),42:("Travel insurance follow-up",4),43:("Last call for travel insurance",4),
}
EXTRA = {"753297":("Confirms the service fee was received (existing client)",2),"753406":("Thanks the client for authorizing a payment",4),
 "7242118":("How to create a Tern account to see the itinerary",2),"7242489":("Agency agreement and client profile request (new client)",2),
 "7242626":("Agency agreement for a returning client",2),"7242629":("Fee received, plus Tern account set-up (new client)",2),
 "7477016":("Entry, visa and health requirement reminder",2),
 "8230819":("Deposit confirmation – Amadeus river cruise",4),"8230881":("Deposit confirmation – Riverside river cruise",4),
 "8230959":("Deposit confirmation – Riviera river cruise",4),"8230980":("Paid-in-full confirmation – Amadeus",4),
 "8231000":("Paid-in-full confirmation – Riverside",4),"8231088":("Paid-in-full confirmation – Riviera",4)}
GROUPS_OLD = {1:"1",2:"2",3:"3",4:"4",5:"5",
          6:"6 · Traveling",7:"7 · Post-trip",8:"Relationship (any time)",0:"As needed (changes, cancellations, out of office)"}

# automation email index by normalized subject (for "Sent by")
auto_subj = {}
for w in W:
    for a in w["autos"]:
        if a[7] == "email": auto_subj.setdefault(norm(a[8]), []).append((w, a))

templates = []
for (tid, fc, name, subj, kinds) in E:
    m = re.match(r"(\d+)\.", name)
    pur, st = EXTRA.get(tid) or P.get(int(m.group(1)) if m else -1, ("", 0))
    if "#2" in name: pur += " (second version)"
    folder = FOLDERS[fc]
    hits = auto_subj.get(norm(subj), [])
    if fc in ("T",):
        sent = "Earlier version – kept for reference"
    elif hits:
        names = sorted({w["name"] + (" (Cruise folder)" if w["folder"] else "") for w, a in hits})
        sent = "Matches an email in: " + "; ".join(names)
    elif fc == "NX":
        sent = "Archived"
    else:
        sent = "Sent manually"
    OVR = {"753217":"Sent manually (an Automation uses the same subject for the agency agreement email)",
           "7275948":"Sent manually (the Workflow version is the new-client email)",
           "7391842":"Matches an email in: All Trips | Booked (sent there with the subject “Safe Travels”)"}
    if tid in OVR: sent = OVR[tid]; hits = [] if tid != "7391842" else [1]
    st = {1:"lead",2:"lead",3:"planning",4:"booked",5:"pretrip",6:"traveling",7:"traveled",8:"rel",0:"asneeded"}[st]
    if tid in ("7242118","7477016") or re.match(r"1[23]\. ", name): st = "planning"
    if re.match(r"(27|29)\. ", name): st = "cancelled"
    templates.append(dict(id=tid, folder=folder, fc=fc, name=name, subject=subj, purpose=pur, stage=st, sent=sent, matched=bool(hits) and fc!="T", links=kinds))

# forms used_by names
tname = {t["id"]: t["name"] for t in templates}
aname = {a[0]: (w["name"], a[1]) for w in W for a in w["autos"]}
forms = []
for (fid, folder, name, kind, nq, fields, mapped) in F:
    uses = []
    for u in FORM_USED.get(fid, []):
        k, i = u.split(":")
        uses.append(("Email template: " + tname[i]) if k == "E" else (f"Automation in {aname[i][0]}: {aname[i][1]}"))
    forms.append(dict(id=fid, folder=folder or "Forms (main list)", name=name, kind=kind, nq=nq, fields=fields, mapped=mapped, used_by=uses))

# ---------- counts ----------
autos = [a for w in W for a in w["autos"]]
tasks = [t for w in W for t in w["tasks"]]
cat = dict(advisor="Modern Travel Journeys", date="2026-11-29", workflows=W, templates=templates, forms=forms)
json.dump(cat, open("catalog.json","w"), indent=1, ensure_ascii=False, default=str)
C = dict(wf=len(W), au=len(autos), au_on=sum(a[2]=="active" for a in autos), au_off=sum(a[2]=="inactive" for a in autos),
         ta=len(tasks), em=len(templates), fo=len(forms),
         au_email=sum(a[7]=="email" for a in autos))
print(C)

# ---------- HTML ----------
ICON = {"email":"✉","task":"✓","update":"⚙","ai":"⚙"}
def chip(kind, title, time, anchor, off=False):
    cls = "chip" + (" task" if kind=="task" else "") + (" off" if off else "")
    return f'<a class="{cls}" href="#{anchor}"><span class="ci" aria-hidden="true">{ICON.get(kind,"▤")}</span><span class="ct">{H(title)}</span><span class="tm">{H(time)}{" · Inactive" if off else ""}</span></a>'

def short(s, n=46):
    s = re.sub(r"^(CRUISE|PREM/LUX|RIVER|Prem Cruise|Prem cruise|River|Prem)\s*:?\s*(\d+\.)?\s*", "", s).strip()
    return s if len(s) <= n else s[:n-1].rstrip() + "…"

import os, shutil

def stat_label(i):
    return STAGES[i-1] + (f" · {SUBS[i]}" if i in SUBS else "")

def item_key(it):
    if len(it) == 4: d = it[2] if it[2] is not None else 999; anc = it[3]
    else: d = it[6] if it[6] is not None else 999; anc = it[5]
    return -d if anc in ("start","before") else d

# ---------- overlay: counts by Trip Status ----------
def stage_cell(w, st):
    e=t=o=off=0
    for a in w["autos"]:
        if auto_stage(w,a)!=st: continue
        if a[2]=="inactive": off+=1
        if a[7]=="email": e+=1
        else: o+=1
    for tk in w["tasks"]:
        if task_stage(w,tk)==st: t+=1
    if not (e or t or o): return ""
    parts=[]
    if e: parts.append(f'<span class="cnt"><span aria-hidden="true">✉</span> {e} email{"s" if e!=1 else ""}</span>')
    if o: parts.append(f'<span class="cnt"><span aria-hidden="true">⚙</span> {o} other</span>')
    if t: parts.append(f'<span class="cnt task"><span aria-hidden="true">✓</span> {t} task{"s" if t!=1 else ""}</span>')
    if off: parts.append(f'<span class="cnt off">{off} inactive</span>')
    return f'<a class="sum" href="#w{w["id"]}">{"".join(parts)}</a>'
lanes = []
for w in W:
    aa = w["aa"]
    lab = f'<a class="lname" href="#w{w["id"]}"><b>{H(w["name"])}</b>{"<span class=sub>Cruise folder</span>" if w["folder"] else ""}<span class="aa{" on" if aa["on"] else ""}">Auto-Apply {"on" if aa["on"] else "off"}</span></a>'
    lanes.append(f'<div class="lane">{lab}' + "".join(f'<div class="cell">{stage_cell(w,i)}</div>' for i in range(1,NCOL+1)) + "</div>")

journey_marks = {1:"Trip created",3:"Client approves",4:"Booked",5:"30 days out",6:"Trip starts",7:"Trip ends"}
head = '<div class="lane head"><div class="lname hd">Workflow</div>' + "".join(f'<div class="sh{" bk" if i in SUBS else ""}">{s}{"<span class=ss>"+SUBS[i]+"</span>" if i in SUBS else ""}</div>' for i,s in enumerate(STAGES,1)) + "</div>"
jl = '<div class="lane journey"><div class="lname hd">Key moments</div>' + "".join(f'<div class="jc">{"<span class=dot></span><span class=jl>"+journey_marks[i]+"</span>" if i in journey_marks else ""}</div>' for i in range(1,NCOL+1)) + "</div>"
rel = '<div class="lane rel"><div class="lname hd">Not tied to a status</div><div class="cell relcell"><span class="rl">No Contact Workflows yet.</span> Birthday, anniversary, passport-expiration and referral emails are in the library and sent by hand. Nothing runs when a trip moves to Cancelled; the cancellation emails are sent by hand.</div></div>'
overlay = head + jl + "".join(lanes) + rel

# ---------- workflow detail cards ----------
def wf_card(w):
    aa = w["aa"]; rows = []
    for a in w["autos"]:
        what = {"email": f'Send email “{H(a[8])}” to {H(a[9])}', "update": f"Update Trip Status to {H(a[8])}",
                "task": f"Create Task: {H(a[8])}", "ai": f"Run AI Agent to draft an email, then create Task: {H(a[8])}"}[a[7]]
        typ = {"email":"Email","update":"Update Trip","task":"Create Task","ai":"AI Agent"}[a[7]]
        pill = '<span class="pill on">Active</span>' if a[2]=="active" else '<span class="pill off">Inactive</span>'
        st = auto_stage(w,a)
        rows.append((st, item_key(a), f'<tr id="a{a[0]}"><td class="nm">{H(a[1])}<div class="sub">{H(stat_label(st))}</div></td><td>Automation · {typ}</td><td>{H(trig_text(a))}</td><td>{what}</td><td>{pill}</td></tr>'))
    for t in w["tasks"]:
        st = task_stage(w,t)
        rows.append((st, item_key(t), f'<tr id="t{t[0]}"><td class="nm">{H(t[1])}<div class="sub">{H(stat_label(st))}</div></td><td>Task</td><td>{H(task_due_text(t))}</td><td>Task for the advisor</td><td><span class="pill task">Task</span></td></tr>'))
    rows.sort(key=lambda r: (r[0], r[1]))
    src = "Earlier cruise set (Cruise folder)" if w["folder"] else "In-house"
    na = len(w["autos"]); ina = sum(a[2]=="inactive" for a in w["autos"])
    return f'''<details class="wf" id="w{w["id"]}"><summary><span class="wfh"><h3>{H(w["name"])}</h3><span class="meta"><span>Trip Workflow</span><span>Folder: {H(w["folder"] or "Workflows (main list)")}</span><span>Source: {src}</span>
<span>Auto-Apply: <b>{"On" if aa["on"] else "Off"}</b> – {H(aa["rule"])}{(" · "+H(aa["type"])) if aa["type"] else ""}</span><span>{na} Automations ({na-ina} active, {ina} inactive) · {len(w["tasks"])} Tasks</span></span>{f'<span class="fp desc">{H(w["desc"])}</span>' if w["desc"] else ""}</span></summary>
<div class="tw"><table class="stack"><thead><tr><th>Step</th><th>Type</th><th>Trigger / timing</th><th>What happens</th><th>Status</th></tr></thead><tbody>{"".join(r for *_,r in rows)}</tbody></table></div></details>'''
wf_html = "\n".join(wf_card(w) for w in W)

# ---------- email templates: dropdown per Trip Status ----------
GROUPS = {"lead":"Lead | New Client and Lead | Existing Client","planning":"Planning","booked":"Booked","pretrip":"Pre-trip countdown (Booked and Prep to Travel)","traveling":"Traveling","traveled":"Traveled","cancelled":"Cancelled","rel":"Relationship (any time)","asneeded":"As needed (changes, out of office)"}
em_html = ""
for g in GROUPS:
    ts = [t for t in templates if t["stage"]==g]
    if not ts: continue
    ts.sort(key=lambda t: (t["fc"]=="T", t["fc"]=="NX", t["name"]))
    nauto = sum(t["matched"] for t in ts)
    rows = "".join(f'<tr id="e{t["id"]}"><td class="nm">{H(t["name"])}<div class="sub">{H(t["folder"])}</div></td><td>{H(t["subject"])}</td><td>{H(t["purpose"])}</td><td>{H(t["sent"])}</td></tr>' for t in ts)
    em_html += f'''<details class="dd"><summary><span class="dt">{H(GROUPS[g])}</span><span class="dc">{len(ts)} template{"s" if len(ts)!=1 else ""}{f" · {nauto} also in a Workflow" if nauto else ""}</span></summary>
<div class="tw"><table class="et stack"><thead><tr><th>Name</th><th>Subject</th><th>Purpose</th><th>Sent by</th></tr></thead><tbody>{rows}</tbody></table></div></details>\n'''

# ---------- forms: dropdown per folder ----------
def form_card(f):
    return f'''<div class="form" id="f{f["id"]}"><h3>{H(f["name"])}</h3><p class="fp"><span class="sub">{H(f["kind"])}{" · saves to the Tern "+H(f["mapped"].lower())+" record" if f["mapped"] else ""}</span></p>
<div class="fk">Key fields</div><p class="fu">{H(f["fields"])}{f" ({f['nq']} custom questions)" if f["nq"] else ""}</p>
<div class="fk">Sent from</div>{"<ul>"+"".join("<li>"+H(u)+"</li>" for u in f["used_by"])+"</ul>" if f["used_by"] else "<p class=fu>Not linked from any email or Automation – shared directly or from the trip.</p>"}</div>'''
fo_html = ""
for folder in ["Forms (main list)","Revised Forms","Archive"]:
    fs = [f for f in forms if f["folder"]==folder]
    linked = sum(bool(f["used_by"]) for f in fs)
    fo_html += f'''<details class="dd"><summary><span class="dt">{H(folder)}</span><span class="dc">{len(fs)} forms · {linked} linked from an email</span></summary>
<div class="forms">{"".join(form_card(f) for f in fs)}</div></details>\n'''

# ---------- good to know ----------
inactive = [(w,a) for w in W for a in w["autos"] if a[2]=="inactive"]
unmatched_forms = [f for f in forms if not f["used_by"] and f["folder"]!="Archive"]
gtk = [
 ("Auto-Apply is on for two Workflows", "<b>All | Trip Status</b> applies itself when a trip moves to Booked, and <b>01c. Fee | Charged</b> when the “Fee charged” tag is added. The other ten have an Auto-Apply rule filled in but switched off, so they run only when you apply them to a trip or use Bulk Apply."),
 (f"{len(inactive)} Automations are Inactive", "They’re counted in the overview, marked Inactive in the Workflow catalog, and won’t send until switched on for a trip. Several are meant to be edited and activated per trip (the cruise Tasks remind you to do this); a few have notes in their names such as “survey decision pending”."),
 ("Two versions of each cruise Workflow", "PREM/LUX and RIVER cruise Workflows exist both in the Cruise folder (fuller, 14–15 Automations) and in the main list (shorter, 4 Automations), and each pair uses the same Auto-Apply tag. Worth deciding which set is current before switching either on."),
 ("Insurance emails appear in more than one Workflow", "“Let’s talk about travel insurance” is sent at Booked by both <b>Payment Reminders</b> and <b>All Trips | Booked</b>, and “Last call for travel insurance!” sits in <b>FIT | Booked</b> and <b>All Trips | Booked</b>. If both Workflows go on one trip, the client could get it twice."),
 ("Automations carry their own copy of each email", "Tern stores the email text inside each Automation. The “Sent by” column matches library templates to Automations by subject line, so a template edit won’t reach the Workflow until it’s re-added. Most cruise emails live only inside their Workflows."),
 ("Trip Status updates are set in two places", "<b>All | Trip Status</b> and <b>Payment Reminders</b> both move trips to Traveling and Traveled. If both are on a trip, the second update simply repeats the first, but keeping status changes only in All | Trip Status makes them easier to manage."),
 ("Proposals and Cancelled are manual", "During Planning, Automations send Tern access, the visa reminder and the approval email, but proposal and follow-up emails (#07–#11) are sent by hand. Nothing is set to run when a trip moves to Cancelled."),
 ("Relationship touches are manual", "There are no Contact Workflows yet. Birthday, anniversary, passport-expiration and referral emails exist as templates and could run from Contact Automations (Birthday, Anniversary, Passport expiration)."),
 ("Two template sets side by side", "The <b>Tique</b> folder holds 40 earlier versions of the numbered starter emails; <b>NEW</b> holds the rewritten versions (4 more are in NEW / Archive). The Tique set isn’t used by any Workflow."),
 ("Small gaps to tidy", "“34. Flight Details Needed” in NEW doesn’t link the Flight Details form yet (the earlier version did). Two cruise check-in reminders have no day count set. The Welcome Home email in FIT | Booked has no recipient chosen."),
 (f"{len(unmatched_forms)} current forms aren’t linked from an email", "Including the website inquiry forms, the agency agreement, the insurance acknowledgment and the call schedulers. That’s fine if you share them from the trip; see each form in the Forms catalog. Five forms are in Archive, three of them client-specific agreements."),
]
gtk_html = "".join(f'<div class="g"><h4>{h}</h4><p>{p}</p></div>' for h,p in gtk)

TITLE = "Modern Travel Journeys – Tern Library Catalog"
page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="Everything in Modern Travel Journeys' Tern library (Workflows, Email Templates, Forms) and where each piece runs on a trip.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Raleway:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="assets/css/styles.css">
</head>
<body>
<header class="hero"><div class="wrap">
  <div class="brand"><div class="wm"><b>VAST</b>365</div><button class="pdf" id="pdf" type="button">Save as PDF</button></div>
  <p class="pdfmsg" id="pdfmsg" hidden>If the print window doesn’t open, use your browser’s Print command (Ctrl+P or ⌘P) and choose “Save as PDF”. Turn on “Background graphics” to keep the colors.</p>
  <div class="kick">Tern Library Catalog</div>
  <h1>Modern Travel Journeys</h1>
  <p class="date">Prepared November 29, 2026 · My Templates (Shared with Me and Tern Community not included)</p>
  <div class="pills"><span>{C["wf"]} Workflows</span><span>{C["au"]} Automations</span><span>{C["ta"]} Tasks</span><span>{C["em"]} Email Templates</span><span>{C["fo"]} Forms</span></div>
</div></header>

<nav class="toc" aria-label="Sections"><div class="wrap"><a href="#metrics">At a glance</a><a href="#notes">Good to know</a><a href="#overlay">Overview</a><a href="#workflows">Workflows</a><a href="#emails">Email templates</a><a href="#forms">Forms</a></div></nav>

<main class="wrap">
<section id="metrics"><div class="metrics">
  <div class="metric"><div class="n">{C["wf"]}</div><div class="l">Workflows</div><div class="s">All Trip Workflows · 2 in the Cruise folder</div></div>
  <div class="metric"><div class="n">{C["au"]}</div><div class="l">Automations</div><div class="s">{C["au_on"]} active · {C["au_off"]} inactive</div></div>
  <div class="metric"><div class="n">{C["ta"]}</div><div class="l">Tasks</div><div class="s">Inside Workflows</div></div>
  <div class="metric"><div class="n">{C["em"]}</div><div class="l">Email Templates</div><div class="s">5 folders</div></div>
  <div class="metric"><div class="n">{C["fo"]}</div><div class="l">Forms</div><div class="s">21 current · 5 archived</div></div>
</div></section>

<section id="notes"><h2>Good to know</h2><p class="lead">Notes from the review, for your next tidy-up.</p>
<div class="gtk">{gtk_html}</div>
<div class="take"><h2>Key takeaway</h2><p>Modern Travel Journeys has a strong, well-labelled library: a full booked-trip journey from 180 days out through the 6-month follow-up, rewritten client emails, and forms for every major step. The next win is choosing one current version of each cruise and insurance sequence, then deciding which Workflows should apply themselves, so the right emails go out without manual steps. A duplicate review is the natural next step.</p></div>
</section>

<section id="overlay"><h2>Overview: how your library runs on a trip</h2>
<p class="lead">Columns are your Trip Statuses. Each row is a Workflow; each cell counts the emails, other Automations and Tasks that run while a trip is in that status, placed by their Trigger and timing. Click a row to see every step in the Workflow catalog.</p>
<div class="ov-wrap"><div class="ov">{overlay}</div></div>
<div class="legend"><span class="cnt">✉ Email Automations</span><span class="cnt">⚙ Other Automations (status update, AI Agent, create Task)</span><span class="cnt task">✓ Tasks</span><span class="cnt off">Inactive (included in the counts)</span></div>
<p class="key">Columns follow the Trip Statuses in this account’s trip settings, in order. Booked covers everything from booking until 30 days before departure; <b>All | Trip Status</b> then moves the trip to Prep to Travel (-30 days), then to Traveling on the start date and Traveled on the end date. Items timed before Trip Starts sit under Booked when they’re more than 30 days out and under Prep to Travel when they’re 30 days or less. Tasks timed “after Task creation” sit under the status their Workflow is applied at; 01c. Fee | Charged sits under Planning because the fee confirmation kicks off planning.</p>
</section>

<section id="workflows"><h2>Workflow catalog</h2><p class="lead">Every Workflow under My Templates. Open a Workflow to see all of its Automations and Tasks in trip order; the line under each step names the Trip Status it runs in.</p>
<div class="dd-tools"><button type="button" class="ddbtn" data-target="workflows" data-open="1">Open all</button><button type="button" class="ddbtn" data-target="workflows" data-open="0">Close all</button></div>
{wf_html}
</section>

<section id="emails"><h2>Email template catalog</h2><p class="lead">All {C["em"]} templates in Library › Emails, grouped by Trip Status. Open a group to see its templates. “Sent by” shows whether an Automation sends the same email.</p>
<div class="dd-tools"><button type="button" class="ddbtn" data-target="emails" data-open="1">Open all</button><button type="button" class="ddbtn" data-target="emails" data-open="0">Close all</button></div>
{em_html}</section>

<section id="forms"><h2>Forms catalog</h2><p class="lead">All {C["fo"]} forms in Library › Forms, grouped by folder. Open a folder to see its forms.</p>
<div class="dd-tools"><button type="button" class="ddbtn" data-target="forms" data-open="1">Open all</button><button type="button" class="ddbtn" data-target="forms" data-open="0">Close all</button></div>
{fo_html}</section>

<footer>Read-only catalog prepared by VAST365 from the Tern account on November 29, 2026. Nothing in Tern was changed.</footer>
</main>
<script src="assets/js/main.js"></script>
</body>
</html>
'''

JS = r'''/* Tern Library Catalog – page behavior (no dependencies) */
(function () {
  // Label table cells for the stacked mobile layout
  document.querySelectorAll('.stack').forEach(function (table) {
    var heads = Array.prototype.map.call(table.rows[0].cells, function (c) { return c.textContent; });
    table.querySelectorAll('tbody td').forEach(function (td) {
      td.setAttribute('data-l', heads[td.cellIndex] || '');
    });
  });

  // Open/close all dropdowns in a section
  document.querySelectorAll('.ddbtn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var open = btn.getAttribute('data-open') === '1';
      document.querySelectorAll('#' + btn.getAttribute('data-target') + ' details').forEach(function (d) { d.open = open; });
    });
  });

  // A link to a row or form inside a closed dropdown opens it first
  function openTarget() {
    var id = decodeURIComponent(location.hash.slice(1));
    if (!id) return;
    var el = document.getElementById(id);
    if (!el) return;
    var d = el.closest('details');
    if (d && !d.open) { d.open = true; el.scrollIntoView(); }
  }
  window.addEventListener('hashchange', openTarget);
  openTarget();

  // Print: expand every dropdown, then restore
  var remembered = [];
  window.addEventListener('beforeprint', function () {
    remembered = [];
    document.querySelectorAll('details').forEach(function (d) { remembered.push(d.open); d.open = true; });
  });
  window.addEventListener('afterprint', function () {
    document.querySelectorAll('details').forEach(function (d, i) { if (remembered[i] === false) d.open = false; });
  });

  // Save as PDF button
  var btn = document.getElementById('pdf');
  var msg = document.getElementById('pdfmsg');
  if (btn) btn.addEventListener('click', function () {
    try { window.print(); } catch (e) { /* blocked in some embedded viewers */ }
    if (msg) msg.hidden = false;
  });
})();
'''

out = "site"
if os.path.exists(out): shutil.rmtree(out)
os.makedirs(f"{out}/assets/css"); os.makedirs(f"{out}/assets/js"); os.makedirs(f"{out}/data"); os.makedirs(f"{out}/tools")
open(f"{out}/index.html","w").write(page)
open(f"{out}/assets/css/styles.css","w").write(open("style.css").read())
open(f"{out}/assets/js/main.js","w").write(JS)
shutil.copy("catalog.json", f"{out}/data/catalog.json")
for f in ("build.py","data.py","style.css"): shutil.copy(f, f"{out}/tools/{f}")
print("written", len(page))
