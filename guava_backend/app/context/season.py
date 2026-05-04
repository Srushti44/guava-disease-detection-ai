from datetime import datetime

def get_current_season() -> str:
    """
    Determines the current Guava biological season (Bahar) in India.
    - Ambe Bahar:  Feb - June  (Bloom: Feb, Fruit: May-July)
    - Mrig Bahar:  June - Oct  (Bloom: June, Fruit: Nov-Jan)
    - Hasta Bahar: Oct - Feb   (Bloom: Oct, Fruit: Mar-Apr)
    """
    month = datetime.now().month
    
    if 2 <= month <= 5:
        return "Ambe Bahar"
    elif 6 <= month <= 9:
        return "Mrig Bahar"
    else:
        return "Hasta Bahar"

def get_season_advice(season: str) -> str:
    advice = {
        "Ambe Bahar": "Fruit development is occurring during peak summer. Ensure intensive irrigation and mulching to prevent moisture loss.",
        "Mrig Bahar": "Post-monsoon fruiting season. High risk of fungal infections due to humidity. Maintain proper pruning for ventilation.",
        "Hasta Bahar": "Winter blooming period. Focus on light irrigation and balanced nutrient application as the tree prepares for spring fruiting."
    }
    return advice.get(season, "")
