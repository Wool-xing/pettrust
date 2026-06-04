from app.services.ai_client import ask_ai


async def assess_dispute(procedure_name: str, charged_amount: float) -> str:
    prompt = f"""你是宠物医疗价格鉴定专家。请鉴定以下收费是否合理：

医疗项目：{procedure_name}
收费金额：¥{charged_amount}

请给出简短鉴定结论（50字以内），说明收费是否在合理范围内。"""
    result = await ask_ai(prompt)
    return result.strip() if result else ""
