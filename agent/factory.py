from agent.hf_agent import SimpleHFAgent
from agent.gemini_agent import get_gemini_agent
from agent.tools import search_patient, check_insurance_eligibility, find_available_slots, book_appointment
import core.config as config

def create_clinical_agent(provider="huggingface", api_key=None):
    tools = [search_patient, check_insurance_eligibility, find_available_slots, book_appointment]
    
    if provider == "huggingface":
        if not api_key:
             raise ValueError("HuggingFace API Key is required.")
        return SimpleHFAgent(config.HF_MODEL_ID, api_key, tools)
    
    elif provider == "gemini":
        if not api_key:
            raise ValueError("Google Gemini API Key is required.")
        
        return get_gemini_agent(api_key, tools)
    
    else:
        raise ValueError(f"Unknown provider: {provider}")
