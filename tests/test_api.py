"""
Automated Test Suite for Urban Air Quality Assistant
Verifies all backend endpoints, calculations, and GenAI reasoning functionality.
"""

import unittest
import json
from app import app
from ai_engine import calculate_impact_metrics, built_in_expert_reasoner, generate_expert_routine

class TestUrbanAirQualityAssistant(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_health_endpoint(self):
        """Test healthcheck endpoint."""
        resp = self.app.get('/api/health')
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["status"], "healthy")
        self.assertGreater(data["cities_count"], 0)
        self.assertIn("gemini_configured", data)

    def test_cities_endpoint(self):
        """Test cities list retrieval."""
        resp = self.app.get('/api/cities')
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("cities", data)
        self.assertGreaterEqual(len(data["cities"]), 5)
        # Verify Delhi NCR exists
        names = [c["name"] for c in data["cities"]]
        self.assertIn("Delhi NCR", names)

    def test_city_aqi_endpoint(self):
        """Test city detailed AQI retrieval, stability, and localized station attribution."""
        # 1. Test Delhi NCR
        resp_delhi = self.app.get('/api/aqi?city=delhi')
        self.assertEqual(resp_delhi.status_code, 200)
        delhi = resp_delhi.get_json()
        self.assertEqual(delhi["name"], "Delhi NCR")
        self.assertGreater(delhi["aqi"], 0)
        self.assertIn("CPCB", delhi["source"])
        self.assertIn("Station DL-04", delhi["source"])
        self.assertIn("hourly_forecast", delhi)

        # 2. Test Mumbai
        resp_mumbai = self.app.get('/api/aqi?city=mumbai')
        self.assertEqual(resp_mumbai.status_code, 200)
        mumbai = resp_mumbai.get_json()
        self.assertEqual(mumbai["name"], "Mumbai")
        self.assertGreater(mumbai["aqi"], 0)
        self.assertIn("MPCB", mumbai["source"])
        self.assertIn("MH-02", mumbai["source"])
        self.assertNotIn("DL-", mumbai["source"])  # Ensure no Delhi station codes on Mumbai

        # 3. Test Stability: Zero conflicting jitter on consecutive calls
        resp_delhi_2 = self.app.get('/api/aqi?city=delhi')
        self.assertEqual(resp_delhi_2.get_json()["aqi"], delhi["aqi"])

    def test_hacks_endpoint(self):
        """Test indoor hacks retrieval."""
        resp = self.app.get('/api/hacks')
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("hacks", data)
        # Verify Corsi-Rosenthal box exists
        hack_ids = [h["id"] for h in data["hacks"]]
        self.assertIn("corsi-rosenthal", hack_ids)
        self.assertIn("inversion-ventilation", hack_ids)

    def test_chat_endpoint_reasoning(self):
        """Test GenAI chat endpoint with custom context."""
        payload = {
            "prompt": "How can I protect my 2-year-old infant during this smog spike?",
            "context": {
                "city": "Delhi NCR",
                "aqi": 348,
                "category": "Hazardous",
                "profile": {
                    "infants": True,
                    "asthma": True
                },
                "commute": {
                    "mode": "metro",
                    "distance_km": 15.0
                }
            }
        }
        resp = self.app.post('/api/chat', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("reply", data)
        self.assertIn("provider", data)
        self.assertIn("impact", data)
        self.assertIn("Infants", data["reply"])

    def test_routine_generation_endpoint(self):
        """Test low-emission routine generation."""
        payload = {
            "city": "Delhi NCR",
            "aqi": 348,
            "profile": {"asthma": True},
            "commute": {"mode": "metro", "distance_km": 12.0},
            "purifier_hours": 10
        }
        resp = self.app.post('/api/routine', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("routine", data)
        self.assertIn("impact", data)
        self.assertIn("Thermal Inversion", data["routine"])

    def test_impact_calculation(self):
        """Test direct impact mathematical metrics."""
        metrics = calculate_impact_metrics(
            aqi=350,
            commute_km=14.0,
            transit_mode="metro",
            air_purifier_hours=10
        )
        self.assertGreater(metrics["co2_saved_kg"], 0.0)
        self.assertGreater(metrics["pm25_avoided_g"], 0.0)
        self.assertGreater(metrics["cigarettes_avoided"], 0.0)
        self.assertGreater(metrics["health_risk_reduction_pct"], 50)

    def test_community_reports(self):
        """Test getting and creating community reports with city filtering."""
        resp = self.app.get('/api/community')
        self.assertEqual(resp.status_code, 200)
        initial_count = len(resp.get_json()["reports"])

        # Test Mumbai specific reports
        resp_mumbai = self.app.get('/api/community?city=mumbai')
        self.assertEqual(resp_mumbai.status_code, 200)
        mumbai_reps = resp_mumbai.get_json()["reports"]
        self.assertGreater(len(mumbai_reps), 0)
        for r in mumbai_reps:
            self.assertEqual(r["city"], "Mumbai")

        # Test Delhi specific reports
        resp_delhi = self.app.get('/api/community?city=delhi')
        self.assertEqual(resp_delhi.status_code, 200)
        delhi_reps = resp_delhi.get_json()["reports"]
        self.assertGreater(len(delhi_reps), 0)
        for r in delhi_reps:
            self.assertIn("Delhi", r["city"])

        # Post new report
        post_data = {
            "city": "Delhi NCR",
            "neighborhood": "Pitampura Block C",
            "type": "Open Biomass Burning",
            "details": "Leaf burning observed in park alley."
        }
        post_resp = self.app.post('/api/community/report', data=json.dumps(post_data), content_type='application/json')
        self.assertEqual(post_resp.status_code, 200)
        self.assertTrue(post_resp.get_json()["success"])

        # Check total count increased
        resp2 = self.app.get('/api/community')
        self.assertEqual(len(resp2.get_json()["reports"]), initial_count + 1)

    def test_community_upvote_endpoint(self):
        """Test upvoting and toggle downvoting a community report."""
        resp = self.app.get('/api/community')
        reports = resp.get_json()["reports"]
        target = reports[0]
        initial_upvotes = target["upvotes"]

        # Upvote (+1)
        upvote_resp = self.app.post(
            '/api/community/upvote',
            data=json.dumps({"report_id": target["id"], "action": "upvote"}),
            content_type='application/json'
        )
        self.assertEqual(upvote_resp.status_code, 200)
        data = upvote_resp.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["upvotes"], initial_upvotes + 1)

        # Toggle Downvote (-1)
        downvote_resp = self.app.post(
            '/api/community/upvote',
            data=json.dumps({"report_id": target["id"], "action": "downvote"}),
            content_type='application/json'
        )
        self.assertEqual(downvote_resp.status_code, 200)
        self.assertEqual(downvote_resp.get_json()["upvotes"], initial_upvotes)

    def test_direct_safety_verdict_morning_asthma(self):
        """Test that walking at 8am for asthmatic mother yields a direct NO verdict."""
        payload = {
            "prompt": "Is it safe for my asthmatic mother to walk at 8am?",
            "context": {
                "city": "Delhi NCR",
                "aqi": 348,
                "category": "Hazardous",
                "safe_ventilation_window": "1:30 PM - 3:30 PM",
                "profile": {
                    "asthma": True,
                    "elderly": True
                }
            }
        }
        resp = self.app.post('/api/chat', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("Direct Answer: NO — Strictly Avoid", data["reply"])
        self.assertIn("Thermal Inversion", data["reply"])
        self.assertIn("1:30 PM - 3:30 PM", data["reply"])

    def test_distance_modulates_cigarettes_and_risk_drop(self):
        """Test that changing commute distance alters cigarettes avoided and health risk reduction."""
        metrics_14km = calculate_impact_metrics(348, 14.0, "metro", air_purifier_hours=10)
        metrics_28km = calculate_impact_metrics(348, 28.0, "metro", air_purifier_hours=10)
        self.assertNotEqual(metrics_14km["cigarettes_avoided"], metrics_28km["cigarettes_avoided"])
        self.assertGreater(metrics_28km["cigarettes_avoided"], metrics_14km["cigarettes_avoided"])
        self.assertNotEqual(metrics_14km["health_risk_reduction_pct"], metrics_28km["health_risk_reduction_pct"])
        self.assertGreater(metrics_28km["health_risk_reduction_pct"], metrics_14km["health_risk_reduction_pct"])

    def test_aqi_scaling_health_risk_drop(self):
        """Test that Health Risk Drop scales with ambient AQI severity (Delhi vs Mumbai vs Tokyo)."""
        metrics_delhi = calculate_impact_metrics(348, 14.0, "metro", air_purifier_hours=10)
        metrics_mumbai = calculate_impact_metrics(184, 14.0, "metro", air_purifier_hours=10)
        metrics_tokyo = calculate_impact_metrics(42, 14.0, "metro", air_purifier_hours=10)

        # Health risk drop should be sensitive to city pollution severity
        self.assertGreater(metrics_delhi["health_risk_reduction_pct"], metrics_mumbai["health_risk_reduction_pct"])
        self.assertGreater(metrics_mumbai["health_risk_reduction_pct"], metrics_tokyo["health_risk_reduction_pct"])
        self.assertEqual(metrics_delhi["health_risk_reduction_pct"], 86)
        self.assertEqual(metrics_mumbai["health_risk_reduction_pct"], 62)
        self.assertEqual(metrics_tokyo["health_risk_reduction_pct"], 41)

    def test_kaze_backend_endpoint(self):
        """Test backend-only /api/kaze route."""
        payload = {
            "prompt": "Is 8am walk safe for asthmatic mother?",
            "context": {
                "city": "Delhi NCR",
                "aqi": 348,
                "category": "Hazardous",
                "safe_ventilation_window": "1:30 PM - 3:30 PM",
                "profile": {"asthma": True, "elderly": True}
            }
        }
        resp = self.app.post('/api/kaze', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIn("reply", data)
        self.assertIn("provider", data)
        self.assertIn("Direct Answer: NO — Strictly Avoid", data["reply"])

    def test_canonical_co2_and_pm25_formula(self):
        """Test canonical formula: 28 km Metro = 4.05 kg CO2 everywhere, invariant across cities."""
        # 1. Exact canonical metric tests
        metrics_28km = calculate_impact_metrics(348, 28.0, "metro")
        self.assertEqual(metrics_28km["co2_saved_kg"], 4.05)
        self.assertEqual(metrics_28km["pm25_avoided_g"], 1.064)

        metrics_14km = calculate_impact_metrics(348, 14.0, "metro")
        self.assertEqual(metrics_14km["co2_saved_kg"], 2.02)
        self.assertEqual(metrics_14km["pm25_avoided_g"], 0.532)

        # 2. Invariance: CO2 & PM2.5 tailpipe saved do NOT vary by city/AQI
        metrics_delhi = calculate_impact_metrics(348, 14.0, "metro")
        metrics_mumbai = calculate_impact_metrics(184, 14.0, "metro")
        self.assertEqual(metrics_delhi["co2_saved_kg"], metrics_mumbai["co2_saved_kg"])
        self.assertEqual(metrics_delhi["pm25_avoided_g"], metrics_mumbai["pm25_avoided_g"])

        # 3. AQI sensitivity: Cigarettes & Health Risk Drop DO vary by AQI
        self.assertNotEqual(metrics_delhi["cigarettes_avoided"], metrics_mumbai["cigarettes_avoided"])
        self.assertGreater(metrics_delhi["cigarettes_avoided"], metrics_mumbai["cigarettes_avoided"])
        self.assertNotEqual(metrics_delhi["health_risk_reduction_pct"], metrics_mumbai["health_risk_reduction_pct"])
        self.assertGreater(metrics_delhi["health_risk_reduction_pct"], metrics_mumbai["health_risk_reduction_pct"])

if __name__ == "__main__":
    unittest.main()
