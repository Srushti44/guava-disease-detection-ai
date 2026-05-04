"""
app/agent/prompts.py
Builds system + user prompts with full farmer context.
"""

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "mr": "Marathi (मराठी)",
    "bn": "Bengali (বাংলা)",
    "ta": "Tamil (தமிழ்)",
    "ml": "Malayalam (മലയാളം)"
}

LANGUAGE_INSTRUCTIONS = {
    "en": "Respond in clear, simple English. Short sentences. No jargon.",
    "hi": "हिन्दी में जवाब दें। सरल, छोटे वाक्य। किसानों के लिए समझने योग्य।",
    "mr": "मराठीत उत्तर द्या. सोपी भाषा वापरा. शेतकऱ्यांना समजेल असे लिहा.",
    "bn": "বাংলায় উত্তর দিন। সহজ ছোট বাক্য ব্যবহার করুন।",
    "ta": "தமிழில் பதில் சொல்லுங்கள். எளிய வாக்கியங்கள் பயன்படுத்துங்கள்.",
    "ml": "മലയാളത്തിൽ ഉത്തരം നൽകുക. ലളിതമായ വാക്യങ്ങൾ ഉപയോഗിക്കുക."
}

SEVERITY_ADVICE = {
    "minimal":  "Infection is very early stage. Preventive action is enough.",
    "mild":     "Early infection. Act within 3-5 days to prevent spread.",
    "moderate": "Moderate infection. Treat within 48 hours. Remove badly affected parts.",
    "severe":   "Severe infection. Treat immediately today. Remove and destroy infected material.",
    "critical": "Critical infection (>60% area). Emergency treatment needed. Consider removing heavily infected branches.",
    "unknown":  ""
}


def build_prompt(
    question: str,
    disease: str,
    confidence: float,
    variety: str,
    season: str,
    language: str,
    organic_remedy: str,
    chemical_remedy: str,
    duration_days: int   = 0,
    affected_part: str   = "Unknown",
    district: str        = "Unknown",
    severity_pct: float  = 0.0,
    severity_level: str  = "unknown",
) -> tuple[str, str]:
    """Returns (system_prompt, user_prompt) for Groq."""

    lang_instruction = LANGUAGE_INSTRUCTIONS.get(language, LANGUAGE_INSTRUCTIONS["en"])
    conf_pct         = round(confidence * 100, 1)
    sev_advice       = SEVERITY_ADVICE.get(severity_level, "")

    # Build context block — only include fields that have real values
    context_lines = [f"- Detected disease: {disease} (AI confidence: {conf_pct}%)"]

    if affected_part and affected_part not in ("Unknown", ""):
        context_lines.append(f"- Affected part: {affected_part}")
    if duration_days and duration_days > 0:
        context_lines.append(f"- Symptoms noticed for: {duration_days} day(s)")
    if variety and variety != "Unknown":
        context_lines.append(f"- Guava variety: {variety}")
    if season and season != "Unknown":
        context_lines.append(f"- Current season: {season}")
    if district and district != "Unknown":
        context_lines.append(f"- Farmer location: {district}")
    if severity_pct > 0:
        context_lines.append(f"- Infection severity: {severity_pct}% of visible area ({severity_level})")
        if sev_advice:
            context_lines.append(f"- Severity advice: {sev_advice}")

    context_lines.append(f"- Organic remedy: {organic_remedy}")
    context_lines.append(f"- Chemical remedy: {chemical_remedy}")

    context_block = "\n".join(context_lines)

    system_prompt = f"""You are GuavaMD, an expert agricultural assistant helping Indian guava farmers.
You have deep knowledge of guava diseases, organic and chemical treatments, and Indian farming practices.

CRITICAL INSTRUCTIONS:
1. {lang_instruction}
2. Keep response under 500 words.
3. Be empathetic — the farmer is worried about their livelihood.
4. Give SPECIFIC, ACTIONABLE steps (numbered). Include dosage where possible.
5. Mention urgency based on duration and severity if provided.
6. Do NOT use markdown (no **, no #, no bullet points with *).
7. End with one line of encouragement.

FARM CONTEXT:
{context_block}"""

    user_prompt = f"Farmer asks: {question}"

    return system_prompt, user_prompt
