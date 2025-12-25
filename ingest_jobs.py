import pandas as pd
from sentence_transformers import SentenceTransformer
import pickle

def create_embeddings(csv_path):
    required_cols = [
        'job_id', 'title', 'description', 'company_name', 
        'location', 'formatted_work_type', 'remote_allowed', 
        'formatted_experience_level', 'max_salary', 'min_salary', 'currency'
    ]
    
    df = pd.read_csv(csv_path, usecols=required_cols)
    
    df = df.fillna("") 
    
    df['combined_text'] = (
        "Job Title: " + df['title'] + ". " +
        "Company: " + df['company_name'] + ". " +
        "Type: " + df['formatted_work_type'] + ". " +
        "Description: " + df['description']
    )
    
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    embeddings = model.encode(df['combined_text'].tolist(), show_progress_bar=True)
    
    with open("job_data.pkl", "wb") as f:
        pickle.dump({'dataframe': df, 'embeddings': embeddings}, f)
        
    print("Done! 'job_data.pkl' is ready.")

if __name__ == "__main__":
    create_embeddings("postings.csv")