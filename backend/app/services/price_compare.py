"""Pet medical price comparison engine — rank hospitals, find best prices, compute savings."""
from collections import defaultdict
from statistics import mean


def compare_hospitals(procedure_name: str, species: str, prices: list[dict]) -> dict:
    """Compare hospitals for a given procedure.

    prices: [{hospital_id, hospital_name, price, procedure_name, pet_species, source_type}, ...]
    """
    filtered = [p for p in prices if procedure_name.lower() in p.get("procedure_name", "").lower() and p.get("pet_species") == species]

    if not filtered:
        return {"procedure": procedure_name, "species": species, "hospitals_found": 0, "rankings": [], "stats": {}}

    # Group by hospital
    by_hospital = defaultdict(list)
    for p in filtered:
        by_hospital[p.get("hospital_name", "unknown")].append(p.get("price", 0))

    rankings = []
    all_prices = []
    for name, hprices in by_hospital.items():
        avg_price = mean(hprices)
        rankings.append({"hospital_name": name, "avg_price": round(avg_price, 2), "min_price": min(hprices), "max_price": max(hprices), "sample_count": len(hprices)})
        all_prices.extend(hprices)

    rankings.sort(key=lambda x: x["avg_price"])

    if len(rankings) >= 2:
        cheapest = rankings[0]
        most_expensive = rankings[-1]
        potential_saving = most_expensive["avg_price"] - cheapest["avg_price"]
        saving_pct = round(potential_saving / most_expensive["avg_price"] * 100, 1) if most_expensive["avg_price"] > 0 else 0
    else:
        potential_saving = 0
        saving_pct = 0

    return {
        "procedure": procedure_name,
        "species": species,
        "hospitals_found": len(rankings),
        "rankings": rankings,
        "stats": {
            "overall_min": min(all_prices) if all_prices else 0,
            "overall_max": max(all_prices) if all_prices else 0,
            "overall_avg": round(mean(all_prices), 2) if all_prices else 0,
            "price_range": max(all_prices) - min(all_prices) if all_prices else 0,
            "potential_saving": round(potential_saving, 2),
            "saving_pct": saving_pct,
        },
        "recommendation": rankings[0]["hospital_name"] if rankings else "",
        "insight": _generate_insight(rankings, procedure_name, potential_saving) if rankings else "",
    }


def find_best_prices(procedures: list[str], species: str, prices: list[dict]) -> list[dict]:
    """For each procedure, find the hospital with the best price."""
    results = []
    for proc in procedures:
        filtered = [p for p in prices if proc.lower() in p.get("procedure_name", "").lower() and p.get("pet_species") == species]
        if filtered:
            best = min(filtered, key=lambda x: x.get("price", 9999))
            results.append({"procedure": proc, "best_hospital": best.get("hospital_name", ""), "best_price": best.get("price", 0), "alternatives_count": len(filtered) - 1})
    return results


def rank_by_procedure_count(prices: list[dict]) -> list[dict]:
    """Rank hospitals by number of different procedures offered."""
    by_hospital = defaultdict(set)
    for p in prices:
        by_hospital[p.get("hospital_name", "unknown")].add(p.get("procedure_name", ""))
    rankings = [{"hospital_name": name, "procedure_count": len(procs), "procedures": sorted(procs)[:10]} for name, procs in sorted(by_hospital.items(), key=lambda x: len(x[1]), reverse=True)]
    return rankings


def _generate_insight(rankings: list[dict], procedure: str, saving: float) -> str:
    if not rankings:
        return ""
    cheapest = rankings[0]
    most_expensive = rankings[-1]
    if saving > 0:
        return f"「{procedure}」在{cheapest['hospital_name']}最便宜(¥{cheapest['avg_price']:.0f})，比{most_expensive['hospital_name']}省¥{saving:.0f}"
    return f"「{procedure}」各医院价格相近，均价¥{cheapest['avg_price']:.0f}"
