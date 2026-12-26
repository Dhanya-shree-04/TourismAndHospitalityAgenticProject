import unittest

from fastapi.testclient import TestClient

from agents.selection.agent import selection_agent
from api.main import app


def build_planner_result():
    return {
        "plans": [
            {"plan_name": "Budget Plan", "estimated_budget": 18000, "description": "Budget option"},
            {"plan_name": "Comfort Plan", "estimated_budget": 26000, "description": "Comfort option"},
            {"plan_name": "Premium Plan", "estimated_budget": 38000, "description": "Premium option"},
        ]
    }


def build_validation_result():
    return {
        "validation_results": [
            {"plan_name": "Budget Plan", "valid": True, "errors": []},
            {"plan_name": "Comfort Plan", "valid": True, "errors": []},
            {"plan_name": "Premium Plan", "valid": False, "errors": ["Budget exceeded"]},
        ]
    }


class SelectionAgentStep4Tests(unittest.TestCase):
    def test_selection_agent_accepts_valid_plan(self):
        planner_result = build_planner_result()
        validation_result = build_validation_result()

        result = selection_agent(planner_result, validation_result, "Budget Plan")

        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_plan"]["plan_name"], "Budget Plan")

    def test_api_select_plan_endpoint_rejects_invalid_selection(self):
        client = TestClient(app)

        payload = {
            "plan_id": "premium-plan",
            "plan": {"plan_name": "Premium Plan"},
            "planner_result": build_planner_result(),
            "validation_result": build_validation_result(),
        }

        response = client.post("/api/trip/select-plan", json=payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["status"], "invalid_selection")

    def test_api_select_plan_endpoint_accepts_normalized_plan_shape(self):
        client = TestClient(app)

        payload = {
            "plan_id": "budget-plan",
            "plan": {"id": "budget-plan", "name": "Budget Plan"},
            "planner_result": {
                "plans": [
                    {"id": "budget-plan", "name": "Budget Plan"},
                    {"id": "comfort-plan", "name": "Comfort Plan"},
                    {"id": "premium-plan", "name": "Premium Plan"},
                ]
            },
            "validation_result": {
                "validation_results": [
                    {"name": "Budget Plan", "valid": True, "errors": []},
                    {"name": "Comfort Plan", "valid": True, "errors": []},
                    {"name": "Premium Plan", "valid": False, "errors": ["Budget exceeded"]},
                ]
            },
        }

        response = client.post("/api/trip/select-plan", json=payload)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "success")


if __name__ == "__main__":
    unittest.main()
