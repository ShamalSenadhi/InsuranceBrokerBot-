"""Underwriting specifications: for every insurance type, the questions a proposal form asks (grouped), how the sum insured/basis is
derived, which published insurer terms matter, and general risk indicators. Indicators help prepare the case; they are NOT insurer rules."""
from datetime import date

YEAR = date.today().year
def S(k, l, o, d=None, g="Cover & basics"): return dict(k=k, l=l, t="s", o=o, d=d, g=g)
def N(k, l, lo, hi, d, step=1, g="Cover & basics"): return dict(k=k, l=l, t="n", lo=lo, hi=hi, d=d, step=step, g=g)
def Y(k, l, g="Risk & history", d="No"): return dict(k=k, l=l, t="s", o=["No", "Yes"], d=d, g=g)
def M(k, l, o, g="Options"): return dict(k=k, l=l, t="m", o=o, g=g)
def T(k, l, g="Cover & basics"): return dict(k=k, l=l, t="t", g=g)

CONDITIONS = ["Diabetes", "Hypertension", "Heart disease", "Cancer (history)", "Asthma / lung disease", "Kidney disease", "Mental health condition", "Other long-term condition"]
HEALTH_RISK = [Y("surg", "Surgery or hospital stay in last 5 years"), Y("meds", "Regular medication"), Y("famhist", "Family history of heart disease, cancer or diabetes"),
               M("cond", "Existing medical conditions (leave empty if none)", CONDITIONS, "Health"),
               N("height", "Height (cm)", 100, 220, 170, 1, "Health"), N("weight", "Weight (kg)", 25, 200, 70, 1, "Health")]

def bmi(p):
    return round(p["weight"] / ((p["height"] / 100) ** 2), 1) if p.get("height") and p.get("weight") else None

def I(level, text, need=""): return (level, text, need)
def lv(high, med): return "high" if high else "med" if med else "ok"

# ---------------- indicators ----------------
def ind_health(p, age_key="age"):
    r = []; a = p[age_key]; b = bmi(p)
    r.append(I(lv(a >= 60, a >= 45), f"Age {a}", "Medical reports" if a >= 50 else ""))
    if b: r.append(I(lv(b >= 35 or b < 17, b >= 30 or b < 18.5), f"BMI {b}", "Height / weight confirmation" if b >= 30 else ""))
    if p.get("smoker") == "Yes": r.append(I("high", "Smoker", "Smoking history"))
    for c in p.get("cond", []): r.append(I("high", f"Declared condition: {c}", f"Doctor's report for {c}"))
    for k, t in (("surg", "Surgery / hospital stay (5 yrs)"), ("meds", "Regular medication")):
        if p.get(k) == "Yes": r.append(I("med", t, "Details and discharge summaries"))
    if p.get("famhist") == "Yes": r.append(I("med", "Family history", "Relatives' conditions and ages"))
    return r

def ind_motor(p):
    r = []; v = YEAR - p["year"]
    r.append(I(lv(v > 15, v > 10), f"Vehicle {v} years old", "Survey / valuation" if v > 15 else ""))
    d = p["dage"]; r.append(I(lv(d >= 70, d < 25), f"Main driver age {d}", ""))
    r.append(I(lv(p["claims"] >= 2, p["claims"] == 1), f"{p['claims']} claim(s) in 3 years", "Claim history letter" if p["claims"] else ""))
    if p["convict"] == "Yes": r.append(I("high", "Traffic convictions / endorsements", "Licence record"))
    if p["cancelled"] == "Yes": r.append(I("high", "Previously cancelled / refused / special terms", "Reason and previous insurer letter"))
    if p["modif"] == "Yes": r.append(I("med", "Modified / non-standard parts", "Details and photos"))
    if p["reg"].startswith("Imported"): r.append(I("high", "Unregistered imported vehicle", "Customs / import documents"))
    if not p["usage"].startswith("Private"): r.append(I("med", f"Use: {p['usage']}", "Permit / business details"))
    if p["value"] > 20000000: r.append(I("high", "High value vehicle (over Rs 20m)", "Survey / valuation"))
    if p["park"].startswith("Street"): r.append(I("med", "Parked on the street", ""))
    if p["mileage"].startswith("Over"): r.append(I("med", "High annual mileage", ""))
    if p["fin"] == "Yes": r.append(I("info", "Leased / financed", "Financier details (interest to be noted)"))
    return r

def ind_life(p):
    r = ind_health(p); inc = p.get("income", 0); sa = p.get("sa", 0)
    if p.get("occ", "").startswith("High"): r.append(I("high", "Hazardous occupation", "Employer letter and duties"))
    elif p.get("occ", "").startswith("Medium"): r.append(I("med", "Field / driving occupation", ""))
    if p.get("hobby") == "Yes": r.append(I("high", "Hazardous hobbies", "Activity details"))
    if p.get("abroad") == "Yes": r.append(I("med", "Lives or works abroad", "Residence / visa details"))
    if inc and sa / max(inc, 1) > 15: r.append(I("high", f"Sum assured is {sa/inc:.0f}x annual income", "Financial underwriting: income proof"))
    elif inc and sa / max(inc, 1) > 10: r.append(I("med", f"Sum assured is {sa/inc:.0f}x annual income", "Income proof"))
    if p.get("existing", 0) + sa > 25000000: r.append(I("med", "Large total life cover with all insurers", "Details of existing policies"))
    return r

# ---------------- specs ----------------
def mk(grp, ex, fc, unit, base, minp, spec, basis, ind, docs, age=None, term=None, mode="pct", want=None):
    return dict(grp=grp, ex=ex, fc=fc, unit=unit, base=base, minp=minp, spec=spec, basis=basis, ind=ind, docs=docs, age=age, term=term, mode=mode)

LIFE_COMMON = [N("age", "Age (next birthday)", 18, 80, 32), S("gender", "Gender", ["Male", "Female"]), Y("smoker", "Smoker (last 12 months)", "Risk & history"),
               S("occ", "Occupation risk", ["Low (office)", "Medium (field / driving)", "High (hazardous)"], None, "Risk & history"), Y("hobby", "Hazardous hobbies (diving, racing, climbing...)"),
               Y("abroad", "Lives or works abroad"), N("income", "Annual income (Rs)", 0, 1000000000, 3000000, 100000, "Risk & history"),
               N("existing", "Existing life cover with all insurers (Rs)", 0, 1000000000, 0, 500000, "Risk & history")] + HEALTH_RISK
LIFE_DOCS = "NIC copy, proposal and health questionnaire, income proof for larger sums, medical reports if requested."

SPECS = {
 "Motor": mk("General", "Motor", ["Motor"], "% of vehicle value / yr", 3.0, 15000, [
    S("vtype", "Vehicle type", ["Car", "SUV / Jeep", "Van", "Motorcycle", "Three-wheeler", "Lorry / goods", "Bus"]), T("make", "Make and model (optional)"), N("year", "Year of manufacture", 1985, YEAR, 2018),
    N("value", "Market value (Rs)", 100000, 500000000, 6000000, 100000), S("cover", "Cover", ["Comprehensive", "Third-party only"]),
    S("usage", "Usage", ["Private", "Hire / rent", "Rental (self-drive)", "Commercial / goods"]), N("cc", "Engine capacity (cc)", 50, 8000, 1500, 50), S("fuel", "Fuel", ["Petrol", "Diesel", "Hybrid", "Electric"]),
    N("dage", "Main driver age", 18, 90, 35, 1, "Risk & history"), N("licyrs", "Years holding a licence", 0, 70, 10, 1, "Risk & history"), N("claims", "Claims in last 3 years", 0, 10, 0, 1, "Risk & history"),
    N("ncb", "Current no-claim bonus % (from last policy)", 0, 75, 0, 5, "Risk & history"), Y("convict", "Traffic convictions / endorsements (5 yrs)"), Y("cancelled", "Policy ever cancelled, refused or special terms"),
    Y("modif", "Modified or non-standard parts"), S("reg", "Registration", ["Registered locally", "Imported - not yet registered"], None, "Risk & history"),
    S("park", "Overnight parking", ["Garage / gated", "Street / open"], None, "Options"), S("mileage", "Annual mileage", ["Under 10,000 km", "10,000-20,000 km", "Over 20,000 km"], None, "Options"),
    Y("fin", "Leased / financed", "Options"), S("area", "Main area of use", ["Colombo / Western", "Other urban", "Rural / hill country"], None, "Options"),
    M("addons", "Cover wanted", ["Windscreen / glass", "Flood / natural disaster", "Riot / strike", "Roadside / towing", "Replacement vehicle", "Agreed value"])],
    lambda p: p["value"], ind_motor, "Vehicle registration (CR), driving licence, previous policy / NCB letter, valuation or survey if requested."),
 "Health (individual / family)": mk("Life & Health", "Health & Medical", ["Health"], "% of cover limit per person / yr", 1.5, 10000, [
    N("age", "Age of main person", 0, 90, 35), N("persons", "People to cover (incl. you)", 1, 10, 1), N("spouse", "Spouse age (0 if none)", 0, 90, 0), N("kids", "Number of children", 0, 8, 0),
    N("limit", "Cover limit per person (Rs)", 100000, 100000000, 1000000, 100000), S("plan", "Plan type", ["Inpatient only", "Inpatient + outpatient (OPD)"]), S("room", "Room entitlement", ["Ward", "Semi-private", "Private"]),
    Y("smoker", "Smoker"), Y("alc", "Regular alcohol use")] + HEALTH_RISK + [M("addons", "Extras wanted", ["Outpatient (OPD)", "Maternity", "Dental / optical", "Overseas treatment", "Ambulance"]),
    Y("preg", "Pregnancy planned within 2 years", "Options")], lambda p: p["limit"] * p["persons"], ind_health, "NIC / passport, health declaration, medical reports if requested.", lambda p: p["age"]),
 "Life - Term": mk("Life & Health", "Term & Protection", ["Life (term)", "Life"], "% of sum assured / yr", 0.20, 6000,
    [N("sa", "Sum assured (Rs)", 500000, 500000000, 5000000, 500000), N("term", "Policy term (years)", 5, 40, 20)] + LIFE_COMMON +
    [M("addons", "Riders wanted", ["Critical illness rider", "Accidental death", "Waiver of premium", "Hospital cash"])], lambda p: p["sa"], ind_life, LIFE_DOCS, lambda p: p["age"], lambda p: p["term"]),
 "Life - Endowment / Savings": mk("Life & Health", "Endowment & Whole Life", ["Life (term)", "Life"], "% of sum assured / yr", 4.0, 12000,
    [N("sa", "Sum assured at maturity (Rs)", 500000, 500000000, 3000000, 500000), N("term", "Policy term (years)", 5, 40, 15), N("ppt", "Premium paying term (years)", 1, 40, 15),
     S("freq", "Premium frequency", ["Monthly", "Quarterly", "Half-yearly", "Yearly", "Single"]), S("goal", "Goal", ["Savings", "Child education", "Retirement", "Mortgage cover"])] + LIFE_COMMON +
    [M("addons", "Riders wanted", ["Critical illness rider", "Accidental death", "Waiver of premium", "Hospital cash"])], lambda p: p["sa"], ind_life, LIFE_DOCS, lambda p: p["age"], lambda p: p["term"]),
 "Life - Investment-linked": mk("Life & Health", "Investment-linked", ["Life (term)", "Life"], "% of annual premium (100 = premium itself)", 100.0, 12000,
    [N("prem", "Planned annual premium (Rs)", 12000, 50000000, 120000, 6000), N("term", "Planned term (years)", 5, 40, 20), N("sa", "Life cover wanted (Rs)", 0, 500000000, 2000000, 500000),
     S("risk", "Investment risk appetite", ["Conservative", "Balanced", "Aggressive"]), Y("topup", "Plan to make top-ups / withdrawals", "Options")] + LIFE_COMMON +
    [M("addons", "Features wanted", ["Partial withdrawal", "Top-up", "Fund options", "Critical illness rider"])], lambda p: p["prem"], ind_life, LIFE_DOCS, lambda p: p["age"], lambda p: p["term"]),
 "Life - Pension / Retirement": mk("Life & Health", "Pension & Annuity", ["Life (term)", "Life"], "% of annual contribution (100 = contribution)", 100.0, 12000,
    [N("contrib", "Planned annual contribution (Rs)", 12000, 50000000, 240000, 6000), N("retire", "Planned retirement age", 45, 75, 60), N("target", "Target monthly pension (Rs)", 10000, 5000000, 100000, 5000),
     N("savings", "Current retirement savings (Rs)", 0, 500000000, 500000, 100000), S("payout", "Payout preference", ["Annuity for life", "Lump sum", "Lump sum + annuity"], None, "Options")] +
    [x for x in LIFE_COMMON if x["k"] in ("age", "gender", "smoker", "income")], lambda p: p["contrib"], lambda p: ind_health({**p, "weight": 0}) + [I("med" if p["retire"] - p["age"] < 15 else "ok", f"{p['retire'] - p['age']} years to retirement", "")],
    "NIC copy, proposal, income proof.", lambda p: p["age"], lambda p: p["retire"] - p["age"]),
 "Life - Child Education": mk("Life & Health", "Child & Education", ["Life (term)", "Life"], "% of sum assured / yr", 4.0, 12000,
    [N("child", "Child's age", 0, 17, 3), N("sa", "Education fund wanted (Rs)", 500000, 200000000, 3000000, 500000), N("term", "Years until the money is needed", 3, 25, 15),
     S("waiver", "Parent premium waiver on death / disability", ["Yes", "No"], "Yes", "Options")] + [x for x in LIFE_COMMON if x["k"] in ("age", "gender", "smoker", "occ", "income")] +
    HEALTH_RISK[3:], lambda p: p["sa"], ind_life, "Parent and child NIC / birth certificate, proposal, income proof.", lambda p: p["age"], lambda p: p["term"]),
 "Critical Illness": mk("Life & Health", "Critical Illness & Hospital", ["Health", "Life (term)", "Life"], "% of sum assured / yr", 0.60, 8000,
    [N("sa", "Sum assured (Rs)", 250000, 200000000, 2000000, 250000), N("term", "Policy term (years)", 5, 40, 20), S("illn", "Number of illnesses covered", ["Basic (10-20)", "Standard (30-40)", "Comprehensive (50+)"])] +
    [x for x in LIFE_COMMON if x["k"] in ("age", "gender", "smoker", "occ", "income")] + HEALTH_RISK, lambda p: p["sa"], ind_life, LIFE_DOCS, lambda p: p["age"], lambda p: p["term"]),
 "Group Life & Health (corporate)": mk("Life & Health", "Group Life & Group Health", ["Life (term)", "Health", "Life"], "% of total sum assured / yr", 0.30, 25000, [
    N("emp", "Number of employees", 1, 100000, 25), N("avgage", "Average age of employees", 18, 70, 35), S("ind", "Industry", ["Office / services", "Retail / hospitality", "Manufacturing", "Construction", "Plantation / agriculture", "Transport / logistics"]),
    N("salmult", "Life cover per employee (x annual salary)", 0, 10, 2), N("avgsal", "Average annual salary (Rs)", 120000, 50000000, 1200000, 60000),
    S("health", "Health cover", ["None", "Inpatient", "Inpatient + outpatient"]), Y("deps", "Cover dependants (spouse / children)", "Options"),
    N("claimsr", "Claims ratio last year (%)", 0, 300, 50, 5, "Risk & history"), Y("prior", "Currently insured with another company", "Risk & history", "Yes"), N("turn", "Staff turnover (% per year)", 0, 100, 10, 5, "Risk & history"),
    M("addons", "Extras", ["Accidental death", "Critical illness rider", "Hospital cash"])], lambda p: p["emp"] * p["salmult"] * p["avgsal"],
    lambda p: [I(lv(p["emp"] < 10, p["emp"] < 20), f"{p['emp']} employees", "Many insurers set a minimum group size"), I(lv(p["claimsr"] > 100, p["claimsr"] > 70), f"Claims ratio {p['claimsr']}%", "Last 3 years' claims experience"),
               I(lv(p["ind"].startswith(("Construction", "Plantation", "Transport")), p["ind"].startswith("Manufacturing")), f"Industry: {p['ind']}", "Job categories and duties"),
               I(lv(p["avgage"] >= 50, p["avgage"] >= 45), f"Average age {p['avgage']}", "Age profile of all members"), I("info", "Free cover limit may apply", "Staff list with sums insured")],
    "Staff list (age, salary), previous claims experience, company registration.", lambda p: p["avgage"]),
 "Personal Accident": mk("General", "Personal Accident", ["Personal Accident"], "% of sum insured / yr", 0.30, 3000, [
    N("age", "Age", 1, 90, 35), N("si", "Sum insured (Rs)", 100000, 200000000, 2000000, 100000), S("occ", "Occupation class", ["1 - Office / clerical", "2 - Field / light manual", "3 - Heavy manual / hazardous"]),
    S("scope", "Cover scope", ["24 hours worldwide", "Occupational only", "Travel only"]), Y("sport", "Risky sports (motor racing, diving, mountaineering)", "Risk & history"), Y("disab", "Existing disability", "Risk & history"),
    M("addons", "Benefits wanted", ["Accidental death", "Permanent disability", "Medical expenses", "Hospital cash", "Weekly benefit"])], lambda p: p["si"],
    lambda p: [I(lv(p["occ"][0] == "3", p["occ"][0] == "2"), f"Occupation class {p['occ'][0]}", "Duties description"), I(lv(p["age"] > 65, p["age"] > 55), f"Age {p['age']}", ""),
               I("high" if p["sport"] == "Yes" else "ok", "Risky sports", "Activity details"), I("high" if p["disab"] == "Yes" else "ok", "Existing disability", "Medical details")], "NIC copy, occupation details.", lambda p: p["age"]),
 "Travel": mk("General", "Travel", ["Travel"], "Rs per person per day", 500.0, 2000, [
    S("trip", "Trip type", ["Single trip", "Annual multi-trip"]), S("region", "Destination", ["Asia", "Europe / Schengen", "USA / Canada", "Worldwide"]), N("days", "Trip length (days)", 1, 365, 10),
    N("travellers", "Travellers", 1, 10, 1), N("age", "Oldest traveller's age", 0, 90, 35), S("medical", "Medical cover (USD)", ["50,000", "100,000", "250,000"]),
    S("purpose", "Purpose", ["Leisure", "Business", "Study", "Pilgrimage", "Work abroad"]), N("tripcost", "Prepaid trip cost (Rs)", 0, 50000000, 500000, 50000), Y("adv", "Adventure sports", "Risk & history"),
    Y("preex", "Pre-existing medical conditions", "Risk & history"), Y("cruise", "Cruise included", "Risk & history"), M("addons", "Cover wanted", ["Medical expenses", "Trip delay / cancellation", "Baggage loss", "Medical evacuation", "Personal liability"])],
    lambda p: 0, lambda p: [I(lv(p["age"] >= 75, p["age"] >= 65), f"Oldest traveller {p['age']}", "Age limits are common"), I(lv(p["region"].startswith("USA"), p["region"].startswith("Europe")), f"Destination: {p['region']}", "High medical cost area" if p["region"].startswith("USA") else ""),
                            I("high" if p["preex"] == "Yes" else "ok", "Pre-existing conditions", "Declaration / medical letter"), I("med" if p["adv"] == "Yes" else "ok", "Adventure sports", "Activities list"),
                            I("med" if p["days"] > 90 else "ok", f"{p['days']} day trip", "")], "Passport copy, itinerary, pre-existing condition declaration.", lambda p: p["age"], None, "per_day"),
 "Home & Fire": mk("General", "Fire & Property", ["Home & Fire"], "% of insured value / yr", 0.15, 5000, [
    N("building", "Building value (Rs)", 0, 1000000000, 15000000, 500000), N("contents", "Contents value (Rs)", 0, 500000000, 2000000, 250000), N("valuables", "Jewellery / valuables (Rs)", 0, 100000000, 0, 100000),
    N("age", "Building age (years)", 0, 100, 10), S("cons", "Construction", ["Concrete / brick", "Brick with timber roof", "Timber / wattle", "Mixed"]), S("roof", "Roof", ["Concrete slab", "Tile", "Asbestos / sheet", "Thatch"]),
    S("occup", "Occupancy", ["Owner-occupied", "Tenanted", "Unoccupied > 30 days"], None, "Risk & history"), Y("flood", "Flood-prone area", "Risk & history"), Y("losses", "Loss or claim in last 5 years", "Risk & history"),
    Y("mort", "Mortgaged to a bank", "Risk & history"), S("fire", "Distance to fire station", ["Under 5 km", "5-15 km", "Over 15 km"], None, "Risk & history"),
    M("sec", "Security in place", ["Burglar alarm", "Security guard", "CCTV", "Fire extinguishers"]), M("addons", "Cover wanted", ["Fire", "Flood", "Burglary", "Natural disasters", "Riot / strike / terrorism", "Business interruption"])],
    lambda p: p["building"] + p["contents"] + p["valuables"],
    lambda p: [I(lv(p["age"] > 40, p["age"] > 30), f"Building {p['age']} years old", "Survey / condition report" if p["age"] > 30 else ""), I("high" if p["flood"] == "Yes" else "ok", "Flood-prone", "Flood history"),
               I(lv(p["cons"].startswith("Timber") or p["roof"].startswith("Thatch"), p["cons"].startswith(("Mixed", "Brick with")) or p["roof"].startswith("Asbestos")), f"Construction: {p['cons']}, roof: {p['roof']}", ""),
               I("high" if p["occup"].startswith("Unocc") else "med" if p["occup"].startswith("Tenant") else "ok", p["occup"], "Occupancy details"), I("high" if p["losses"] == "Yes" else "ok", "Past losses", "Loss details and repairs"),
               I("high" if p["valuables"] > 2000000 else "ok", "High value valuables", "Valuation certificate"), I("info" if p["mort"] == "Yes" else "ok", "Mortgaged", "Bank interest to be noted")], "Title deed, valuation, photos of the property.", lambda p: None),
 "Business / SME Package": mk("General", "Fire & Property", ["Home & Fire"], "% of total insured value / yr", 0.25, 8000, [
    S("btype", "Business type", ["Shop / retail", "Restaurant / food", "Office", "Warehouse", "Factory / workshop", "Hotel / guest house"]), N("bld", "Building value (Rs)", 0, 2000000000, 0, 1000000),
    N("stock", "Stock value (Rs)", 0, 2000000000, 5000000, 500000), N("mach", "Machinery / equipment (Rs)", 0, 2000000000, 3000000, 500000), N("turn", "Annual turnover (Rs)", 0, 20000000000, 30000000, 1000000),
    N("emp", "Employees", 0, 5000, 8), N("bi", "Business interruption months wanted", 0, 24, 6, 1, "Options"), Y("haz", "Hazardous goods / processes (fuel, chemicals, welding)", "Risk & history"),
    Y("flood", "Flood-prone location", "Risk & history"), Y("losses", "Loss or claim in last 5 years", "Risk & history"), S("fire", "Fire protection", ["None", "Extinguishers only", "Alarm + extinguishers", "Sprinklers"], None, "Risk & history"),
    M("addons", "Cover wanted", ["Fire", "Flood", "Burglary", "Riot / strike / terrorism", "Business interruption", "Natural disasters"], "Options")],
    lambda p: p["bld"] + p["stock"] + p["mach"],
    lambda p: [I("high" if p["haz"] == "Yes" else "ok", "Hazardous goods / processes", "Risk survey"), I("high" if p["flood"] == "Yes" else "ok", "Flood-prone", ""), I("high" if p["losses"] == "Yes" else "ok", "Past losses", "Loss record"),
               I(lv(p["fire"] == "None", p["fire"] == "Extinguishers only"), f"Fire protection: {p['fire']}", "Fire safety certificate"), I(lv(p["btype"].startswith(("Restaurant", "Factory")), p["btype"].startswith("Hotel")), f"Business: {p['btype']}", "Process description")],
    "Business registration, valuation / stock list, fire safety certificate, loss record.", lambda p: None),
 "Marine Cargo": mk("General", "Marine & Cargo", ["Marine"], "% of sum insured / yr", 0.20, 5000, [
    S("cargo", "Commodity", ["General cargo", "Perishable", "Hazardous / chemicals", "Machinery", "Bulk (grain, coal...)", "Vehicles"]), S("mode", "Transport mode", ["Sea", "Air", "Road", "Multi-modal"]),
    S("route", "Route", ["Import", "Export", "Domestic"]), N("si", "Sum insured per shipment (Rs)", 100000, 5000000000, 5000000, 500000), S("pack", "Packing", ["Containerised", "Break bulk", "Loose / bulk"]),
    S("terms", "Trade terms", ["CIF", "CFR", "FOB", "Ex-works"]), N("annual", "Annual shipments value (Rs) for open cover (0 if single)", 0, 20000000000, 0, 1000000),
    S("clause", "Cover clause", ["Institute Cargo Clauses (C) - basic", "Institute Cargo Clauses (B)", "Institute Cargo Clauses (A) - all risks"], None, "Options"),
    Y("vage", "Vessel older than 15 years", "Risk & history"), Y("wars", "War / strikes cover wanted", "Options"), Y("losses", "Cargo loss in last 3 years", "Risk & history"), M("addons", "Cover wanted", ["War / strikes", "Warehouse to warehouse", "Theft / pilferage"])],
    lambda p: p["si"], lambda p: [I("high" if p["cargo"].startswith(("Hazardous", "Perishable")) else "ok", f"Commodity: {p['cargo']}", "Packing and handling details"), I("high" if p["vage"] == "Yes" else "ok", "Old vessel", "Vessel classification"),
                                  I("med" if p["pack"] != "Containerised" else "ok", f"Packing: {p['pack']}", ""), I("high" if p["losses"] == "Yes" else "ok", "Cargo losses", "Loss record")], "Invoice, packing list, bill of lading / airway bill, letter of credit terms.", lambda p: None),
 "Engineering (CAR / Machinery)": mk("General", "Engineering", ["Engineering"], "% of contract value / yr", 0.35, 25000, [
    S("proj", "Project type", ["Building", "Road / bridge", "Power / energy", "Water / drainage", "Machinery installation", "Machinery breakdown"]), N("cv", "Contract / machinery value (Rs)", 1000000, 20000000000, 50000000, 1000000),
    N("dur", "Project duration (months)", 1, 120, 12), N("exp", "Contractor experience (years)", 0, 60, 10, 1, "Risk & history"), Y("subc", "Subcontractors used", "Risk & history"), Y("adj", "Adjoining structures / public roads nearby", "Risk & history"),
    Y("slope", "Flood, landslide or soft-ground location", "Risk & history"), N("tpl", "Third-party liability limit (Rs)", 0, 5000000000, 5000000, 1000000, "Options"), N("mage", "Machine age (years, breakdown cover)", 0, 40, 0, 1, "Options"),
    M("addons", "Cover wanted", ["Third-party liability", "Maintenance period", "Existing property", "Debris removal"], "Options")], lambda p: p["cv"],
    lambda p: [I(lv(p["exp"] < 3, p["exp"] < 7), f"Contractor experience {p['exp']} yrs", "Company profile"), I("high" if p["slope"] == "Yes" else "ok", "Flood / landslide / soft ground", "Geotechnical report"), I("med" if p["subc"] == "Yes" else "ok", "Subcontractors", "Contract chain"),
               I("med" if p["adj"] == "Yes" else "ok", "Adjoining structures / public", "Site plan"), I(lv(p["dur"] > 36, p["dur"] > 24), f"{p['dur']} months", "Programme / schedule"), I("med" if p["mage"] > 15 else "ok", f"Machine age {p['mage']} yrs", "Service records")],
    "Contract, BOQ, programme, site plan, geotechnical report, contractor profile.", lambda p: None),
 "Public & Product Liability": mk("General", "Liability", ["Liability"], "% of annual turnover / yr", 0.10, 15000, [
    S("btype", "Business type", ["Office / services", "Retail / hospitality", "Manufacturing", "Construction", "Healthcare", "Food and beverage"]), N("turn", "Annual turnover (Rs)", 1000000, 50000000000, 50000000, 1000000),
    N("emp", "Employees", 0, 10000, 15), N("limit", "Limit of indemnity per claim (Rs)", 1000000, 5000000000, 10000000, 1000000), Y("public", "Premises open to the public", "Risk & history"),
    Y("exp", "Products exported (especially USA / Canada)", "Risk & history"), Y("haz", "Hazardous activities or products", "Risk & history"), N("claims", "Claims in last 5 years", 0, 20, 0, 1, "Risk & history"),
    M("addons", "Cover wanted", ["Public liability", "Product liability", "Products recall", "Legal costs"], "Options")], lambda p: p["turn"],
    lambda p: [I("high" if p["exp"] == "Yes" else "ok", "Exports (USA / Canada exposure)", "Export markets and volumes"), I("high" if p["haz"] == "Yes" else "ok", "Hazardous products / activities", "Risk assessment"),
               I(lv(p["claims"] >= 2, p["claims"] == 1), f"{p['claims']} claims in 5 years", "Claims history"), I("med" if p["public"] == "Yes" else "ok", "Public access to premises", "Safety measures")], "Business registration, turnover declaration, claims history, safety policies.", lambda p: None),
 "Professional Indemnity": mk("General", "Liability", ["Liability"], "% of annual fees / yr", 1.0, 20000, [
    S("prof", "Profession", ["Doctor / medical", "Engineer / architect", "Lawyer", "Accountant / auditor", "IT / software", "Consultant", "Insurance broker / adviser"]), N("fees", "Annual fees / revenue (Rs)", 500000, 5000000000, 20000000, 500000),
    N("limit", "Limit of indemnity (Rs)", 1000000, 5000000000, 10000000, 1000000), N("years", "Years in practice", 0, 60, 8, 1, "Risk & history"), N("claims", "Claims / complaints in last 5 years", 0, 20, 0, 1, "Risk & history"),
    Y("retro", "Cover needed for work done before the policy starts (retroactive)", "Risk & history"), Y("abroad", "Work for overseas clients", "Risk & history"), M("addons", "Cover wanted", ["Defamation", "Loss of documents", "Legal costs"], "Options")], lambda p: p["fees"],
    lambda p: [I(lv(p["claims"] >= 2, p["claims"] == 1), f"{p['claims']} claims in 5 years", "Claim details"), I(lv(p["years"] < 2, p["years"] < 5), f"{p['years']} years in practice", "CV / qualifications"), I("med" if p["retro"] == "Yes" else "ok", "Retroactive cover", "Prior acts declaration"),
               I(lv(p["prof"].startswith("Doctor"), p["prof"].startswith(("Engineer", "Lawyer"))), f"Profession: {p['prof']}", ""), I("med" if p["abroad"] == "Yes" else "ok", "Overseas clients", "Jurisdiction")], "Proposal form, qualifications, contract templates, claims history.", lambda p: None),
 "Workmen's Compensation": mk("General", "Miscellaneous", ["Misc"], "% of annual payroll / yr", 0.60, 10000, [
    N("emp", "Employees", 1, 100000, 30), N("payroll", "Annual payroll (Rs)", 500000, 20000000000, 40000000, 1000000), S("cls", "Work class", ["Office / clerical", "Light manual", "Heavy manual", "Hazardous (height, machinery, chemicals)"]),
    N("claims", "Injury claims in last 3 years", 0, 50, 0, 1, "Risk & history"), Y("contr", "Contract / casual labour used", "Risk & history"), Y("safety", "Written safety programme and PPE", "Risk & history", "Yes"), M("addons", "Cover wanted", ["Medical expenses", "Death", "Permanent disability"], "Options")],
    lambda p: p["payroll"], lambda p: [I(lv(p["cls"].startswith("Hazardous"), p["cls"].startswith("Heavy")), f"Work class: {p['cls']}", "Job descriptions"), I(lv(p["claims"] >= 3, p["claims"] >= 1), f"{p['claims']} injury claims (3 yrs)", "Claims record"),
                                       I("med" if p["contr"] == "Yes" else "ok", "Contract / casual labour", "Headcount of contractors"), I("high" if p["safety"] == "No" else "ok", "Safety programme", "Safety documents")], "Payroll records, staff by job class, claims record, safety policy.", lambda p: None),
 "Agriculture & Livestock": mk("General", "Agriculture & Crop", ["Agriculture"], "% of sum insured / yr", 3.0, 3000, [
    S("crop", "Crop or livestock", ["Paddy", "Tea", "Rubber", "Coconut", "Vegetables / fruit", "Cattle / dairy", "Poultry"]), N("size", "Area (acres) or animal count", 1, 100000, 5), N("si", "Sum insured (Rs)", 50000, 1000000000, 1000000, 50000),
    S("irr", "Water source", ["Rain-fed", "Irrigated"]), S("zone", "Climate zone", ["Wet zone", "Intermediate zone", "Dry zone"]), Y("loss", "Crop or livestock loss in last 3 years", "Risk & history"),
    Y("pest", "Known pest or disease problem in the area", "Risk & history"), M("addons", "Perils wanted", ["Drought", "Flood", "Pest / disease", "Wild animal damage", "Fire"], "Options")], lambda p: p["si"],
    lambda p: [I("high" if p["loss"] == "Yes" else "ok", "Previous loss", "Loss history"), I("med" if p["irr"] == "Rain-fed" and p["zone"] == "Dry zone" else "ok", f"{p['irr']} in {p['zone']}", "Rainfall records"), I("high" if p["pest"] == "Yes" else "ok", "Pest / disease pressure", "Local agriculture officer report")],
    "Land ownership / lease, crop calendar, extension officer letter, animal tags.", lambda p: None),
 "Miscellaneous (Cash / Fidelity / Burglary)": mk("General", "Miscellaneous", ["Misc"], "% of sum insured / yr", 0.35, 5000, [
    S("sub", "Cover type", ["Cash in transit", "Cash in safe / premises", "Fidelity guarantee (employee dishonesty)", "Burglary / theft", "Money (all risks)"]), N("si", "Limit / sum insured (Rs)", 100000, 1000000000, 2000000, 100000),
    N("annual", "Annual cash carryings or exposure (Rs)", 0, 20000000000, 20000000, 1000000), N("staff", "Employees handling cash", 0, 500, 3), S("secu", "Security", ["Armoured transport", "Security guards", "No special security"], None, "Risk & history"),
    Y("loss", "Loss in last 5 years", "Risk & history"), Y("audit", "Regular internal audit / cash counts", "Risk & history", "Yes")], lambda p: p["si"],
    lambda p: [I("high" if p["secu"].startswith("No") else "ok", f"Security: {p['secu']}", "Security arrangements"), I("high" if p["loss"] == "Yes" else "ok", "Previous loss", "Loss details"), I("med" if p["audit"] == "No" else "ok", "No regular audit", "Controls description"),
               I("med" if p["si"] > 10000000 else "ok", "High limit", "")], "Proposal, security details, audit reports, staff vetting records.", lambda p: None),
}

CATS_BY_GROUP = {g: [k for k, v in SPECS.items() if v["grp"] == g] for g in ("General", "Life & Health")}
