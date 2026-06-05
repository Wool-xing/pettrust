"""Pet medical advanced tools — cost estimator, reputation scoring, insurance compare, wellness score."""
from statistics import mean
from collections import defaultdict


# ── Treatment Cost Estimator ──

PROCEDURE_COST_RANGES = {
    "常规体检": {"cat": (150, 400), "dog": (180, 500)},
    "疫苗": {"cat": (100, 250), "dog": (120, 300)},
    "血液生化": {"cat": (250, 700), "dog": (300, 800)},
    "X光": {"cat": (120, 350), "dog": (150, 400)},
    "B超": {"cat": (200, 500), "dog": (250, 600)},
    "洁牙": {"cat": (350, 1000), "dog": (400, 1200)},
    "绝育手术": {"cat": (300, 1200), "dog": (400, 1500)},
    "驱虫": {"cat": (40, 150), "dog": (50, 200)},
    "骨折内固定": {"cat": (1500, 5000), "dog": (2000, 8000)},
    "肿瘤切除": {"cat": (2000, 8000), "dog": (3000, 12000)},
    "眼科检查": {"cat": (200, 600), "dog": (200, 600)},
    "心脏超声": {"cat": (300, 800), "dog": (400, 1000)},
}


def estimate_treatment_cost(procedures: list[str], species: str, city_tier: str = "二线") -> dict:
    """Estimate total cost for a list of procedures."""
    species_key = "cat" if species in ("猫", "cat") else "dog"
    city_multiplier = {"一线": 1.3, "二线": 1.0, "三线": 0.7}.get(city_tier, 1.0)

    items = []
    total_low = 0
    total_high = 0

    for proc in procedures:
        ranges = PROCEDURE_COST_RANGES.get(proc, {}).get(species_key, (100, 500))
        low = round(ranges[0] * city_multiplier, 0)
        high = round(ranges[1] * city_multiplier, 0)
        total_low += low
        total_high += high
        items.append({"procedure": proc, "range_low": low, "range_high": high})

    return {
        "procedures": items,
        "total_range": {"low": round(total_low, 0), "high": round(total_high, 0), "estimated": round((total_low + total_high) / 2, 0)},
        "species": species,
        "city_multiplier": city_multiplier,
        "note": "费用为市场参考范围，实际价格因医院和病情复杂程度而异",
    }


# ── Hospital Reputation Scoring ──


def calculate_reputation(hospital: dict, prices: list[dict], disputes: list[dict]) -> dict:
    """Composite reputation score for a hospital."""
    score = 50  # baseline

    # Rating component (0-20)
    rating = hospital.get("rating_avg", 0) or 0
    review_count = hospital.get("review_count", 0) or 0
    rating_score = min(20, rating * 4) if rating > 0 else 10
    if review_count > 100:
        rating_score += 2
    score += rating_score

    # Price fairness (0-20)
    if prices:
        avg_price = mean(p.get("price", 0) for p in prices)
        # Compare to market average (simplified)
        market_avg = 300  # rough average
        if avg_price < market_avg * 0.8:
            score += 20
        elif avg_price < market_avg * 1.2:
            score += 15
        else:
            score += 5
    else:
        score += 10

    # Dispute rate (0-20)
    if disputes:
        dispute_rate = len(disputes) / max(1, review_count) * 100
        if dispute_rate < 1:
            score += 20
        elif dispute_rate < 3:
            score += 10
        else:
            score += 0
    else:
        score += 20

    # Verification bonus
    if hospital.get("verified"):
        score += 10

    # Transparency (has prices listed)
    transparency = min(10, len(prices) // 5 * 2)
    score += transparency

    status = "excellent" if score >= 80 else "good" if score >= 60 else "fair" if score >= 40 else "poor"

    return {
        "hospital_name": hospital.get("name", ""),
        "score": min(100, score),
        "status": status,
        "breakdown": {"rating": rating_score, "price_fairness": "高" if score - rating_score - 0 > 50 else "中", "dispute_rate": "低" if len(disputes) < 2 else "有争议记录", "verified": hospital.get("verified", False)},
        "recommendation": "推荐就医" if score >= 70 else "谨慎选择" if score >= 50 else "不建议",
    }


# ── Insurance Plan Comparison ──

SAMPLE_INSURANCE_PLANS = [
    {"provider": "众安保险", "product_name": "宠物医疗险·基础版", "monthly_premium": 29.9, "annual_limit": 5000, "reimbursement_ratio": 0.7, "deductible": 200, "waiting_period": 30, "age_limit": "8周-10岁", "features": ["意外+疾病", "定点医院直赔"]},
    {"provider": "众安保险", "product_name": "宠物医疗险·升级版", "monthly_premium": 59.9, "annual_limit": 15000, "reimbursement_ratio": 0.8, "deductible": 0, "waiting_period": 30, "age_limit": "8周-10岁", "features": ["意外+疾病", "0免赔", "定点医院直赔", "体检报销"]},
    {"provider": "平安保险", "product_name": "爱宠医保·基础", "monthly_premium": 39.9, "annual_limit": 8000, "reimbursement_ratio": 0.7, "deductible": 300, "waiting_period": 15, "age_limit": "3月-8岁", "features": ["意外+疾病", "不限医院"]},
    {"provider": "平安保险", "product_name": "爱宠医保·尊享", "monthly_premium": 89.9, "annual_limit": 30000, "reimbursement_ratio": 0.9, "deductible": 0, "waiting_period": 15, "age_limit": "3月-8岁", "features": ["意外+疾病", "0免赔", "进口药", "手术津贴"]},
    {"provider": "太平洋保险", "product_name": "宠物责任险", "monthly_premium": 19.9, "annual_limit": 100000, "reimbursement_ratio": 0.8, "deductible": 500, "waiting_period": 0, "age_limit": "不限", "features": ["第三方责任", "咬伤赔付"]},
]


def compare_insurance(pet: dict, annual_spend: float) -> dict:
    """Compare insurance plans and calculate which saves money for this pet."""
    results = []
    for plan in SAMPLE_INSURANCE_PLANS:
        annual_premium = plan["monthly_premium"] * 12
        # Simplified: if spending exceeds premium + deductible, insurance saves money
        covered_spend = min(annual_spend, plan["annual_limit"])
        reimbursement = max(0, (covered_spend - plan["deductible"]) * plan["reimbursement_ratio"])
        net_cost = annual_premium + annual_spend - reimbursement
        saving = annual_spend - net_cost

        results.append({**plan, "annual_premium": round(annual_premium, 2), "estimated_reimbursement": round(reimbursement, 2), "net_annual_cost": round(net_cost, 2), "estimated_saving": round(saving, 2), "worth_it": saving > 0})

    results.sort(key=lambda x: x["estimated_saving"], reverse=True)

    return {
        "pet": pet,
        "annual_spend_estimate": round(annual_spend, 2),
        "plans": results,
        "best_value": results[0] if results else None,
        "recommendation": f"推荐 {results[0]['product_name']}（{results[0]['provider']}），预计年省 ¥{results[0]['estimated_saving']:.0f}" if results and results[0]["worth_it"] else "当前医疗支出较低，基础版保险性价比更高",
    }


# ── Pet Wellness Score ──


def calculate_wellness(pet: dict, visits: list[dict], vaccinations: list[dict]) -> dict:
    """Composite pet wellness score (0-100)."""
    score = 60  # baseline
    findings = []

    # Age factor
    age = pet.get("age", 0) or 0
    if age < 1:
        score += 5
        findings.append("幼年宠物，需要更多关注和疫苗接种")
    elif age > 7:
        score -= 10
        findings.append("老年宠物，建议增加体检频率至每半年一次")

    # Weight (simplified BMI-like check)
    weight = pet.get("weight_kg", 0) or 0
    species = pet.get("species", "")
    if species in ("猫", "cat"):
        ideal = 4.5
        if weight > ideal * 1.5:
            score -= 15
            findings.append(f"体重 {weight}kg 严重超重（理想 {ideal}kg）")
        elif weight > ideal * 1.2:
            score -= 5
            findings.append(f"体重 {weight}kg 偏重")
    elif species in ("狗", "dog"):
        ideal = 15
        if weight > ideal * 2:
            score -= 15
            findings.append(f"体重 {weight}kg 严重超重")
        elif weight > ideal * 1.3:
            score -= 5
            findings.append(f"体重 {weight}kg 偏重")

    # Vaccination status
    if not vaccinations:
        score -= 20
        findings.append("无疫苗接种记录，建议尽快接种")
    elif len(vaccinations) < 2:
        score -= 5
        findings.append("疫苗接种不完整")

    # Visit frequency
    if len(visits) == 0:
        score -= 15
        findings.append("无就诊记录，建议安排年度体检")
    elif len(visits) >= 2:
        score += 5

    # Medical history
    med_history = pet.get("medical_history", []) or []
    if med_history:
        if isinstance(med_history, list) and len(med_history) > 2:
            score -= 5
            findings.append("有较多既往病史")
        elif isinstance(med_history, dict) and len(med_history) > 2:
            score -= 5

    status = "excellent" if score >= 85 else "good" if score >= 70 else "fair" if score >= 50 else "needs_attention"

    return {"score": max(0, min(100, score)), "status": status, "findings": findings}
