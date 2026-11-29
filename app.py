"""
Urban Air Quality Assistant - Backend Flask Application
Serves interactive UI and provides GenAI-powered REST API endpoints
for winter smog guidance, daily routines, indoor air hacks, and impact metrics.
"""

import os
import json
import time
import random
import logging
from flask import Flask, render_template, request, jsonify
from ai_engine import query_assistant, calculate_impact_metrics, built_in_expert_reasoner, generate_expert_routine

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("UrbanAirQualityApp")

app = Flask(__name__, static_folder="static", template_folder="templates")

# Load cities & hacks data
DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "cities.json")
with open(DATA_FILE, "r", encoding="utf-8") as f:
    DATABASE = json.load(f)

# In-memory community reports storage (with seed community data across cities)
COMMUNITY_REPORTS = [
    # Delhi NCR
    {
        "id": "rep-del-1",
        "city": "Delhi NCR",
        "neighborhood": "Rohini Sector 16",
        "type": "Open Biomass Burning",
        "details": "Dry leaves and plastic waste being burned near the community park.",
        "status": "Reported to Civic Authorities",
        "timestamp": "18 mins ago",
        "upvotes": 14
    },
    {
        "id": "rep-del-2",
        "city": "Delhi NCR",
        "neighborhood": "Dwarka Expressway",
        "type": "Uncovered Construction Dust",
        "details": "High PM10 plume due to uncovered demolition debris on active corridor.",
        "status": "Inspection Queued",
        "timestamp": "42 mins ago",
        "upvotes": 29
    },
    {
        "id": "rep-del-3",
        "city": "Delhi NCR",
        "neighborhood": "Anand Vihar ISBT",
        "type": "Heavy Diesel Fleet Idling",
        "details": "Continuous interstate bus idling creating dense localized particulate pocket.",
        "status": "Transport Marshals Notified",
        "timestamp": "1 hr ago",
        "upvotes": 35
    },
    # Mumbai
    {
        "id": "rep-bom-1",
        "city": "Mumbai",
        "neighborhood": "Bandra Kurla Complex (BKC)",
        "type": "Construction Site Fugitive Dust",
        "details": "High-rise commercial construction operating without perimeter anti-smog water mist cannons.",
        "status": "Notice Dispatched by MPCB",
        "timestamp": "22 mins ago",
        "upvotes": 18
    },
    {
        "id": "rep-bom-2",
        "city": "Mumbai",
        "neighborhood": "Chembur East Corridor",
        "type": "Refinery Flare & Diesel Exhaust",
        "details": "Elevated VOC and particulate accumulation near industrial transit corridor.",
        "status": "Air Sensor Flagged",
        "timestamp": "55 mins ago",
        "upvotes": 24
    },
    {
        "id": "rep-bom-3",
        "city": "Mumbai",
        "neighborhood": "Deonar Dumping Ground Border",
        "type": "Slow Smoldering Waste Smoke",
        "details": "Low-temperature smoldering emitting visible acrid haze into residential wards.",
        "status": "Civic Fire Team On-Site",
        "timestamp": "2 hrs ago",
        "upvotes": 41
    },
    # Pune
    {
        "id": "rep-pun-1",
        "city": "Pune",
        "neighborhood": "Shivajinagar Bus Terminus",
        "type": "Heavy Commercial Bus Idling",
        "details": "Dense diesel particulate accumulation around depot during evening inversion.",
        "status": "Traffic Branch Alerted",
        "timestamp": "30 mins ago",
        "upvotes": 16
    },
    {
        "id": "rep-pun-2",
        "city": "Pune",
        "neighborhood": "Hadapsar Industrial Zone",
        "type": "Industrial Scrap Burning",
        "details": "Unauthorized open rubber/plastic disposal emitting toxic black plume.",
        "status": "MPCB Inspection Initiated",
        "timestamp": "1 hr ago",
        "upvotes": 22
    },
    # Solapur
    {
        "id": "rep-sol-1",
        "city": "Solapur",
        "neighborhood": "Saat Rasta Chowk",
        "type": "Roadside Dust & Traffic Resuspension",
        "details": "Heavy vehicular dust resuspension at major intersection without sweeping.",
        "status": "Municipal Sweeper Requested",
        "timestamp": "40 mins ago",
        "upvotes": 12
    },
    {
        "id": "rep-sol-2",
        "city": "Solapur",
        "neighborhood": "MIDC Textile Cluster",
        "type": "Small Boiler Solid Fuel Burning",
        "details": "Non-compliant biomass briquette boiler exhaust drifting towards residential housing.",
        "status": "Under Civic Review",
        "timestamp": "3 hrs ago",
        "upvotes": 19
    },
    # Bengaluru
    {
        "id": "rep-blr-1",
        "city": "Bengaluru",
        "neighborhood": "Silk Board Junction",
        "type": "Bottleneck Fleet Emissions",
        "details": "Severe bumper-to-bumper congestion trapping ultrafine carbon particles at street level.",
        "status": "Real-time Traffic Sync Active",
        "timestamp": "15 mins ago",
        "upvotes": 37
    },
    # Kolkata
    {
        "id": "rep-ccu-1",
        "city": "Kolkata",
        "neighborhood": "Victoria Memorial Buffer Zone",
        "type": "Coal Chulha Street Food Smoke",
        "details": "Commercial night food stalls using raw soft coal, raising local PM2.5 spike.",
        "status": "LPG Conversion Drive Flagged",
        "timestamp": "45 mins ago",
        "upvotes": 28
    },
    # Lahore
    {
        "id": "rep-lhe-1",
        "city": "Lahore",
        "neighborhood": "Gulberg III",
        "type": "Diesel Generator Idling",
        "details": "Continuous thick black exhaust from heavy commercial generator.",
        "status": "Green Squad Alerted",
        "timestamp": "1 hr ago",
        "upvotes": 8
    },
    # Salt Lake City
    {
        "id": "rep-slc-1",
        "city": "Salt Lake City",
        "neighborhood": "Sugar House",
        "type": "Residential Wood Smoke",
        "details": "Wood stove operating during mandatory Red Air Day burning ban.",
        "status": "Notice Dispatched",
        "timestamp": "3 hrs ago",
        "upvotes": 12
    },
    # Tokyo
    {
        "id": "rep-tyo-1",
        "city": "Tokyo",
        "neighborhood": "Shinjuku Station West Corridor",
        "type": "Construction Dust & Machine Exhaust",
        "details": "Localized fine particulate spike near redevelopment excavation site.",
        "status": "Compliant Water Spray Deployed",
        "timestamp": "2 hrs ago",
        "upvotes": 9
    },
    # New York
    {
        "id": "rep-nyc-1",
        "city": "New York",
        "neighborhood": "Queens Midtown Tunnel Approach",
        "type": "Idling Diesel Trucks",
        "details": "Fleet queue idling exceeding 3-minute anti-idling municipal ordinance.",
        "status": "DEP Citizen Complaint Logged",
        "timestamp": "1 hr ago",
        "upvotes": 15
    },
    # London
    {
        "id": "rep-lon-1",
        "city": "London",
        "neighborhood": "Marylebone Road Low Emission Zone",
        "type": "Non-Compliant Commercial Van",
        "details": "Pre-Euro 6 delivery fleet emitting heavy soot along pedestrian canyon corridor.",
        "status": "ULEZ Camera Automatic Fine",
        "timestamp": "2 hrs ago",
        "upvotes": 21
    },
    # Beijing
    {
        "id": "rep-bjs-1",
        "city": "Beijing",
        "neighborhood": "Dongsi Monitoring District",
        "type": "Heating Boiler Secondary Particulates",
        "details": "Nocturnal temperature inversion layer trapping district heating micro-emissions.",
        "status": "Municipal Green Dispatch Active",
        "timestamp": "50 mins ago",
        "upvotes": 33
    }
]


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response


@app.route("/")
def index():
    """Serves the main application page."""
    return render_template("index.html")


@app.route("/api/health")
def health():
    """Healthcheck endpoint."""
    return jsonify({
        "status": "healthy",
        "version": "1.0.0",
        "cities_count": len(DATABASE.get("cities", []))
    })


@app.route("/api/cities")
def get_cities():
    """Returns available cities with summarized AQI."""
    cities_summary = [
        {
            "id": c["id"],
            "name": c["name"],
            "country": c["country"],
            "continent": c.get("continent", "Global"),
            "aqi": c["aqi"],
            "category": c["category"],
            "primary_pollutant": c["primary_pollutant"]
        }
        for c in DATABASE.get("cities", [])
    ]
    return jsonify({"cities": cities_summary})


@app.route("/api/aqi")
def get_city_aqi():
    """Get detailed AQI and winter smog dynamics for a specific city from verified reference telemetry."""
    city_id = request.args.get("city", "delhi").lower().strip()
    
    # Match city
    found = None
    for c in DATABASE.get("cities", []):
        if c["id"].lower() == city_id or c["name"].lower() == city_id:
            found = c
            break
            
    if not found:
        # Default fallback to first city (Delhi)
        found = DATABASE["cities"][0]
        
    res = dict(found)
    
    # Single source of truth: maintain canonical verified values without conflicting random jitter
    res["aqi"] = int(found["aqi"])
    res["pm25"] = float(found.get("pm25", 100))
    res["pm10"] = float(found.get("pm10", 150))
    res["no2"] = float(found.get("no2", 30))
    res["category"] = found.get("category", "Moderate")
    
    # City-specific regulatory monitoring body and ground station attribution
    station_map = {
        "delhi": ("Central Pollution Control Board (CPCB)", "Station DL-04 (Anand Vihar)"),
        "mumbai": ("Maharashtra Pollution Control Board (MPCB)", "Station MH-02 (Bandra Kurla Complex)"),
        "pune": ("Maharashtra Pollution Control Board (MPCB)", "Station MH-12 (Shivajinagar)"),
        "solapur": ("MPCB Continuous Ambient Telemetry", "Station MH-13 (Saat Rasta)"),
        "bengaluru": ("Karnataka State Pollution Control Board (KSPCB)", "Station KA-01 (BTM Layout)"),
        "kolkata": ("West Bengal Pollution Control Board (WBPCB)", "Station WB-03 (Victoria Memorial)"),
        "lahore": ("Punjab Environmental Protection Dept (EPD)", "Station PK-02 (Gulberg)"),
        "salt-lake-city": ("Utah Division of Air Quality (UDAQ)", "Station UT-02 (Hawthorne)"),
        "tokyo": ("Tokyo Metropolitan Environmental Bureau", "Station TK-01 (Shinjuku)"),
        "new-york": ("NYS Dept of Environmental Conservation", "Station NY-08 (Queens College)"),
        "london": ("London Air Quality Network (LAQN)", "Station LD-05 (Marylebone)"),
        "beijing": ("Beijing Municipal Ecology & Environment", "Station BJ-01 (Dongsi)")
    }
    cid = found["id"].lower()
    agency, station = station_map.get(cid, (f"{found.get('country', 'Local')} Air Quality Network", f"Station {found.get('id', '01').upper()}"))
    res["source"] = f"{agency} • {station} • Verified Baseline Profile"
    res["data_mode"] = "Simulated Demo Telemetry (Regulatory Baseline)"
    return jsonify(res)


@app.route("/api/hacks")
def get_indoor_hacks():
    """Returns curated indoor air quality hacks."""
    return jsonify({"hacks": DATABASE.get("hacks", [])})


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    GenAI chat endpoint:
    Accepts user prompt and current contextual profile.
    """
    data = request.get_json(force=True, silent=True) or {}
    prompt = data.get("prompt", "").strip()
    if not prompt:
        return jsonify({"error": "Prompt cannot be empty"}), 400

    context = data.get("context", {})
    user_api_key = data.get("api_key")
    
    # Enrich context if minimal
    if not context.get("city"):
        context["city"] = "Delhi NCR"
    if not context.get("aqi"):
        context["aqi"] = 348
    if not context.get("category"):
        context["category"] = "Hazardous"
        
    result = query_assistant(prompt, context, user_api_key=user_api_key)
    return jsonify(result)


@app.route("/api/routine", methods=["POST"])
def generate_routine():
    """Generates an optimized low-emission daily routine based on lifestyle."""
    data = request.get_json(force=True, silent=True) or {}
    city = data.get("city", "Delhi NCR")
    aqi = int(data.get("aqi", 312))
    profile = data.get("profile", {})
    commute = data.get("commute", {
        "mode": "metro",
        "distance_km": 14.0,
        "work_schedule": "hybrid"
    })
    
    routine_text = generate_expert_routine(city, aqi, profile, commute)
    impact = calculate_impact_metrics(
        aqi=aqi,
        commute_km=float(commute.get("distance_km", 14.0)),
        transit_mode=commute.get("mode", "metro"),
        air_purifier_hours=int(data.get("purifier_hours", 8))
    )
    
    return jsonify({
        "routine": routine_text,
        "impact": impact
    })


@app.route("/api/impact", methods=["POST"])
def compute_impact():
    """Computes direct impact metrics for user's lifestyle choices."""
    data = request.get_json(force=True, silent=True) or {}
    aqi = int(data.get("aqi", 312))
    commute_km = float(data.get("commute_km", 12.0))
    transit_mode = data.get("transit_mode", "metro")
    carpool_count = int(data.get("carpool_count", 2))
    purifier_hours = int(data.get("purifier_hours", 8))
    
    metrics = calculate_impact_metrics(
        aqi=aqi,
        commute_km=commute_km,
        transit_mode=transit_mode,
        carpool_count=carpool_count,
        air_purifier_hours=purifier_hours
    )
    
    # Generate detailed narrative of impact (slider km is already roundtrip)
    narrative = (
        f"By using {transit_mode.replace('_', ' ').title()} over a solo vehicle for your {commute_km:.1f} km roundtrip "
        f"and running a HEPA air cleaner for {purifier_hours} hours, you successfully avoided {metrics['co2_saved_kg']} kg of CO₂ "
        f"(≈ {metrics['smartphone_charges']} smartphone charges) and {metrics['pm25_avoided_g']} g of tailpipe PM2.5 in your community. "
        f"This shields your lungs from the toxic particulate equivalent of {metrics['cigarettes_avoided']} cigarettes today!"
    )
    
    return jsonify({
        "metrics": metrics,
        "explanation": narrative
    })


@app.route("/api/community", methods=["GET"])
def get_community():
    """Returns community smog reports and initiatives filtered by city."""
    city_filter = request.args.get("city")
    if city_filter:
        cf = city_filter.lower().strip()
        reports = [r for r in COMMUNITY_REPORTS if cf in r["city"].lower() or r["city"].lower() in cf]
        if not reports:
            # Provide realistic contextual alerts for any requested city
            reports = [
                {
                    "id": f"rep-{abs(hash(cf)) % 10000}-1",
                    "city": city_filter.title(),
                    "neighborhood": f"{city_filter.title()} Ring Road / Core",
                    "type": "Localized Fleet Traffic Inversion",
                    "details": f"High fine particulate accumulation during calm morning air boundary.",
                    "status": "Civic Traffic Sync Active",
                    "timestamp": "28 mins ago",
                    "upvotes": 12
                },
                {
                    "id": f"rep-{abs(hash(cf)) % 10000}-2",
                    "city": city_filter.title(),
                    "neighborhood": f"{city_filter.title()} Sector 4 Corridor",
                    "type": "Demolition Roadside Dust",
                    "details": f"Uncovered construction aggregate causing localized PM10 resuspension.",
                    "status": "Water Mist Truck Dispatched",
                    "timestamp": "1 hr ago",
                    "upvotes": 19
                }
            ]
    else:
        reports = COMMUNITY_REPORTS
    return jsonify({"reports": reports})


@app.route("/api/community/upvote", methods=["POST"])
def upvote_community_report():
    """Allows community members to upvote or toggle verified local smog violation reports."""
    data = request.get_json(force=True, silent=True) or {}
    report_id = data.get("report_id")
    action = data.get("action", "upvote")  # "upvote" or "downvote"
    
    for r in COMMUNITY_REPORTS:
        if r["id"] == report_id:
            if action == "downvote":
                r["upvotes"] = max(0, r["upvotes"] - 1)
            else:
                r["upvotes"] += 1
            return jsonify({"success": True, "status": "success", "upvotes": r["upvotes"]})
            
    # For dynamically generated fallback reports, calculate updated simulated count
    current_count = int(data.get("current_count", 10))
    new_count = max(0, current_count - 1) if action == "downvote" else current_count + 1
    return jsonify({"success": True, "status": "success", "upvotes": new_count})


@app.route("/api/community/report", methods=["POST"])
def submit_community_report():
    """Allows community members to report local smog emission violations."""
    data = request.get_json(force=True, silent=True) or {}
    city = data.get("city", "Delhi NCR")
    neighborhood = data.get("neighborhood", "").strip()
    rep_type = data.get("type", "Open Biomass Burning")
    details = data.get("details", "").strip()
    
    if not neighborhood or not details:
        return jsonify({"error": "Neighborhood and details are required"}), 400
        
    new_report = {
        "id": f"rep-{len(COMMUNITY_REPORTS) + 1}",
        "city": city,
        "neighborhood": neighborhood,
        "type": rep_type,
        "details": details,
        "status": "Under Civic Review",
        "timestamp": "Just now",
        "upvotes": 1
    }
    COMMUNITY_REPORTS.insert(0, new_report)
    return jsonify({"success": True, "report": new_report})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting Urban Air Quality Assistant on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False)
