import fitz  #PyMuPDF
import json
import google.generativeai as genai
import os

def extract_text_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    return text

def parse_cv_with_gemini(raw_text):
    genai.configure(api_key="AIzaSyAaeYMUCzdNDajMIhCugGyGxDo_CVclwuU")
    
    model = genai.GenerativeModel('gemini-2.5-flash')

    prompt = f"""
    You are a data parser. Extract the following from this CV text into JSON format:
    - name (string)
    - skills (list of strings)
    - years_experience (integer or 0 if none)
    - current_role (string)
    - summarized_profile (a 3-sentence summary of the candidate)

    CV TEXT:
    {raw_text} 
    """
    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"}
    )
    
    return json.loads(response.text)

# raw_text = extract_text_from_pdf("Benjamin Eleazar Manafe Resume.pdf")
# user_profile = parse_cv_with_gemini(raw_text)

# from pprint import pprint
# pprint(f"Identified Skills: {user_profile}")

