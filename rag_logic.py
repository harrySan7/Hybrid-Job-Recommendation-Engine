import google.generativeai as genai
import os

genai.configure(api_key="AIzaSyAaeYMUCzdNDajMIhCugGyGxDo_CVclwuU") 

def generate_explanation(user_profile, job_details):
    """
    Args:
        user_profile (dict): From your extract_cv.py
        job_details (dict): From your search_logic.py
    """
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
    Act as a senior technical recruiter.
    
    CANDIDATE SUMMARY:
    {user_profile.get('summarized_profile', 'N/A')}
    Top Skills: {', '.join(user_profile.get('skills', []))}
    
    JOB DESCRIPTION:
    Title: {job_details['title']}
    Company: {job_details['company']}
    Description: {job_details['description']}
    
    TASK:
    Write a 3-sentence explanation telling the candidate EXACTLY why they are a good fit for this role. 
    Do not be generic. Mention a specific skill match.
    Use a professional but encouraging tone.
    """
    
    response = model.generate_content(prompt)
    return response.text