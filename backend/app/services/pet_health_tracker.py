"""Pet health timeline — medical history visualization, cost tracking, vaccination schedule."""
from datetime import date, timedelta
from collections import defaultdict


def build_health_timeline(pet: dict, price_records: list[dict], dispute_cases: list[dict]) -> dict:
    """Build a pet's health timeline with medical events and cost tracking."""
    events = []

    # Previous medical history (from pet profile)
    if pet.get("medical_history"):
        for entry in pet["medical_history"] if isinstance(pet["medical_history"], list) else []:
            events.append({"date": entry.get("date", ""), "type": "medical_history", "description": entry.get("description", ""), "cost": entry.get("cost", 0)})

    # Price records (visits)
    total_cost = 0
    for pr in price_records:
        events.append({"date": str(pr.get("reported_at", ""))[:10], "type": "visit", "description": f"{pr.get('procedure_name', '')} ({pr.get('hospital_name', '')})", "cost": pr.get("price", 0), "hospital": pr.get("hospital_name", "")})
        total_cost += pr.get("price", 0)

    # Disputes
    for dc in dispute_cases:
        events.append({"date": str(dc.get("created_at", ""))[:10], "type": "dispute", "description": f"争议: {dc.get('procedure_name', '')} ¥{dc.get('charged_amount', 0)}", "status": dc.get("status", ""), "ai_result": dc.get("ai_assessment", "")})

    events.sort(key=lambda x: x.get("date", ""), reverse=True)

    # Cost breakdown by procedure type
    cost_by_procedure = defaultdict(float)
    for pr in price_records:
        cost_by_procedure[pr.get("procedure_name", "其他")] += pr.get("price", 0)

    return {
        "pet_name": pet.get("name", ""),
        "species": pet.get("species", ""),
        "breed": pet.get("breed", ""),
        "age": pet.get("age", 0),
        "events": events,
        "total_cost": round(total_cost, 2),
        "cost_breakdown": [{"procedure": k, "total": round(v, 2)} for k, v in sorted(cost_by_procedure.items(), key=lambda x: x[1], reverse=True)],
        "event_count": len(events),
    }


def get_vaccination_schedule(pet: dict) -> list[dict]:
    """Get recommended vaccination schedule based on pet species and age."""
    species = pet.get("species", "").lower()
    age = pet.get("age", 0) or 0

    if species in ("猫", "cat"):
        schedule = [
            {"name": "猫三联(首免)", "age_desc": "8周龄", "interval": "首免后3-4周加强一次", "importance": "required"},
            {"name": "猫三联(加强)", "age_desc": "12周龄", "interval": "此后每年一次", "importance": "required"},
            {"name": "狂犬疫苗", "age_desc": "12周龄以上", "interval": "每年一次", "importance": "required"},
            {"name": "猫白血病疫苗", "age_desc": "根据风险评估", "interval": "遵医嘱", "importance": "optional"},
        ]
    elif species in ("狗", "dog"):
        schedule = [
            {"name": "犬五联(首免)", "age_desc": "6周龄", "interval": "首免后3-4周加强一次", "importance": "required"},
            {"name": "犬五联(加强)", "age_desc": "10周龄", "interval": "此后每年一次", "importance": "required"},
            {"name": "狂犬疫苗", "age_desc": "12周龄以上", "interval": "每年一次", "importance": "required"},
            {"name": "犬窝咳疫苗", "age_desc": "根据风险", "interval": "遵医嘱", "importance": "optional"},
        ]
    else:
        schedule = []

    return schedule


def get_health_score(pet: dict, events: list[dict]) -> dict:
    """Calculate pet health score based on care frequency and issues."""
    score = 100
    findings = []

    # Check vaccination status
    if pet.get("age", 0) and pet["age"] > 0 and len(events) == 0:
        findings.append("无就诊记录，建议尽快安排首次体检和疫苗接种")
        score -= 30

    # Check dispute history
    dispute_count = sum(1 for e in events if e.get("type") == "dispute")
    if dispute_count > 0:
        findings.append(f"有{dispute_count}次争议记录")

    # Weight check (simplified)
    weight = pet.get("weight_kg", 0) or 0
    if weight > 0:
        if pet.get("species", "") in ("猫", "cat") and weight > 8:
            findings.append("体重偏高，建议控制饮食")
            score -= 10
        elif pet.get("species", "") in ("狗", "dog") and weight > 30:
            findings.append("体重偏高，建议增加运动")
            score -= 10

    return {"score": max(0, score), "status": "good" if score >= 70 else "needs_attention", "findings": findings}
