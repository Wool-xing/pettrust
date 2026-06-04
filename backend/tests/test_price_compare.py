"""Unit tests for price_compare — pure logic."""
from app.services.price_compare import compare_hospitals, find_best_prices, rank_by_procedure_count


class TestCompareHospitals:
    def test_empty_prices(self):
        result = compare_hospitals("洗牙", "猫", [])
        assert result["hospitals_found"] == 0

    def test_single_hospital(self):
        prices = [
            {"hospital_name": "爱宠医院", "price": 300, "procedure_name": "洗牙", "pet_species": "猫", "source_type": "ugc"}
        ]
        result = compare_hospitals("洗牙", "猫", prices)
        assert result["hospitals_found"] == 1
        assert result["rankings"][0]["hospital_name"] == "爱宠医院"

    def test_multiple_hospitals_ranked(self):
        prices = [
            {"hospital_name": "A医院", "price": 500, "procedure_name": "洗牙", "pet_species": "猫", "source_type": "ugc"},
            {"hospital_name": "B医院", "price": 300, "procedure_name": "洗牙", "pet_species": "猫", "source_type": "ugc"},
            {"hospital_name": "C医院", "price": 400, "procedure_name": "洗牙", "pet_species": "猫", "source_type": "ugc"},
        ]
        result = compare_hospitals("洗牙", "猫", prices)
        assert result["hospitals_found"] == 3
        assert result["rankings"][0]["hospital_name"] == "B医院"  # cheapest first
        assert result["stats"]["potential_saving"] > 0
        assert result["recommendation"]
        assert result["insight"]

    def test_filter_by_species(self):
        prices = [
            {"hospital_name": "A", "price": 300, "procedure_name": "洗牙", "pet_species": "猫", "source_type": "ugc"},
            {"hospital_name": "B", "price": 200, "procedure_name": "洗牙", "pet_species": "狗", "source_type": "ugc"},
        ]
        result = compare_hospitals("洗牙", "猫", prices)
        assert result["hospitals_found"] == 1


class TestFindBestPrices:
    def test_find_best_for_each_procedure(self):
        prices = [
            {"hospital_name": "A", "price": 500, "procedure_name": "洗牙", "pet_species": "猫"},
            {"hospital_name": "B", "price": 300, "procedure_name": "洗牙", "pet_species": "猫"},
            {"hospital_name": "A", "price": 800, "procedure_name": "绝育", "pet_species": "猫"},
            {"hospital_name": "B", "price": 600, "procedure_name": "绝育", "pet_species": "猫"},
        ]
        result = find_best_prices(["洗牙", "绝育"], "猫", prices)
        assert len(result) == 2
        assert result[0]["best_hospital"] == "B"
        assert result[0]["best_price"] == 300


class TestRankByProcedureCount:
    def test_rank_by_count(self):
        prices = [
            {"hospital_name": "A", "procedure_name": "洗牙", "pet_species": "猫"},
            {"hospital_name": "A", "procedure_name": "绝育", "pet_species": "猫"},
            {"hospital_name": "B", "procedure_name": "洗牙", "pet_species": "猫"},
        ]
        result = rank_by_procedure_count(prices)
        assert result[0]["hospital_name"] == "A"
        assert result[0]["procedure_count"] == 2
