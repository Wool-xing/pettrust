"""Unit tests for pet health tracker + advanced pet tools."""
from app.services.pet_health_tracker import (
    build_health_timeline, get_vaccination_schedule, get_health_score
)
from app.services.advanced_pet_tools import estimate_treatment_cost, calculate_reputation


class TestHealthTimeline:
    def test_empty_pet(self):
        result = build_health_timeline({}, [], [])
        assert result["pet_name"] == ""
        assert result["total_cost"] == 0

    def test_with_visits(self):
        pet = {"name": "咪咪", "species": "猫", "breed": "英短", "age": 2}
        prices = [
            {"procedure_name": "洗牙", "hospital_name": "爱宠", "price": 300, "reported_at": "2026-06-01"},
            {"procedure_name": "疫苗", "hospital_name": "爱宠", "price": 150, "reported_at": "2026-03-01"},
        ]
        result = build_health_timeline(pet, prices, [])
        assert result["total_cost"] == 450
        assert result["event_count"] == 2

    def test_cost_breakdown(self):
        pet = {"name": "旺财", "species": "狗"}
        prices = [
            {"procedure_name": "洗牙", "hospital_name": "A", "price": 400},
            {"procedure_name": "洗牙", "hospital_name": "B", "price": 350},
        ]
        result = build_health_timeline(pet, prices, [])
        assert result["cost_breakdown"][0]["total"] == 750

    def test_with_medical_history(self):
        pet = {"name": "球球", "medical_history": [
            {"date": "2025-01-01", "description": "骨折手术", "cost": 5000}
        ]}
        result = build_health_timeline(pet, [], [])
        assert result["event_count"] == 1

    def test_with_disputes(self):
        pet = {"name": "豆豆"}
        disputes = [{"created_at": "2026-05-01", "procedure_name": "绝育", "charged_amount": 2000, "status": "open"}]
        result = build_health_timeline(pet, [], disputes)
        assert result["event_count"] == 1


class TestVaccinationSchedule:
    def test_cat_vaccines(self):
        schedule = get_vaccination_schedule({"species": "猫", "age": 1})
        assert len(schedule) >= 3

    def test_dog_vaccines(self):
        schedule = get_vaccination_schedule({"species": "狗", "age": 1})
        assert len(schedule) >= 3

    def test_unknown_species(self):
        schedule = get_vaccination_schedule({"species": "兔子"})
        assert schedule == []


class TestHealthScore:
    def test_no_events_lowers_score(self):
        pet = {"name": "猫", "species": "猫", "age": 2}
        result = get_health_score(pet, [])
        assert result["score"] <= 70

    def test_overweight_cat(self):
        pet = {"name": "胖猫", "species": "猫", "weight_kg": 10}
        result = get_health_score(pet, [])
        assert result["score"] < 100
        assert any("体重" in f for f in result["findings"])

    def test_healthy_pet(self):
        pet = {"name": "健康猫", "species": "猫", "weight_kg": 4, "age": 2}
        events = [{"type": "visit"}]
        result = get_health_score(pet, events)
        assert result["status"] == "good"


class TestEstimateTreatmentCost:
    def test_single_procedure(self):
        result = estimate_treatment_cost(["洗牙"], "猫")
        assert result["total_range"]["low"] > 0
        assert result["total_range"]["high"] >= result["total_range"]["low"]

    def test_city_multiplier(self):
        tier1 = estimate_treatment_cost(["疫苗"], "猫", "一线")
        tier3 = estimate_treatment_cost(["疫苗"], "猫", "三线")
        assert tier1["total_range"]["estimated"] > tier3["total_range"]["estimated"]

    def test_unknown_procedure_defaults(self):
        result = estimate_treatment_cost(["未知手术"], "猫")
        assert result["total_range"]["low"] > 0


class TestCalculateReputation:
    def test_baseline_score(self):
        result = calculate_reputation(
            {"name": "测试医院", "rating_avg": 4.5, "review_count": 100, "verified": True},
            [], []
        )
        assert result["score"] >= 50

    def test_no_ratings(self):
        result = calculate_reputation(
            {"name": "新医院"},
            [], []
        )
        assert "score" in result


class TestCompareInsurance:
    def test_compare_insurance_dog(self):
        from app.services.advanced_pet_tools import compare_insurance
        result = compare_insurance({"species":"dog","age":3}, 2000.0)
        assert "plans" in result

    def test_compare_insurance_cat(self):
        from app.services.advanced_pet_tools import compare_insurance
        result = compare_insurance({"species":"cat","age":1}, 1000.0)
        assert "plans" in result

class TestCalculateWellness:
    def test_wellness_basic(self):
        from app.services.advanced_pet_tools import calculate_wellness
        result = calculate_wellness({"species":"dog","name":"Buddy"}, [], [])
        assert "score" in result

    def test_wellness_with_data(self):
        from app.services.advanced_pet_tools import calculate_wellness
        result = calculate_wellness({"species":"cat","name":"Kitty"}, [], [{"name":"Rabies","date":"2026-01-01"}])
        assert "score" in result

