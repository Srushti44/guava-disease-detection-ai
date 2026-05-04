from app.recommendations.disease_library import disease_library_service
from app.context.season import get_current_season, get_season_advice
from app.context.variety_lookup import variety_service

def generate_recommendation(disease_name: str, district: str) -> str:
    """
    Builds a comprehensive recommendation string.
    """
    info = disease_library_service.get_info(disease_name)
    season = get_current_season()
    season_advice = get_season_advice(season)
    variety = variety_service.get_variety(district)
    
    if not info:
        return f"No specific library data for {disease_name}. Please consult an expert."

    # Build the main text
    text = f"Diagnosis Result: {disease_name}\\n"
    text += f"Detected Context: Growing {variety} variety during {season}.\\n\\n"
    
    text += f"Organic Remedy: {info['organic_remedy']}\\n\\n"
    text += f"Chemical Remedy: {info['chemical_remedy']}\\n\\n"
    
    text += f"Seasonal Advice: {season_advice}\\n"
    text += f"Contact: {info['contact_info']}"
    
    return text
