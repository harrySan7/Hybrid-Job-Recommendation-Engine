import pickle
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

class JobSearchEngine:
    def __init__(self, pkl_path="job_data.pkl"):
        print("Loading Job Database...")
        with open(pkl_path, "rb") as f:
            data = pickle.load(f)
            self.df = data['dataframe']
            self.embeddings = data['embeddings']
        
        # Clean data types
        if 'min_salary' in self.df.columns:
            self.df['min_salary'] = pd.to_numeric(self.df['min_salary'], errors='coerce').fillna(0)
        
        if 'max_salary' in self.df.columns:
            self.df['max_salary'] = pd.to_numeric(self.df['max_salary'], errors='coerce').fillna(0)

        # Pre-calculate unique locations
        self.unique_locations = sorted(self.df['location'].dropna().astype(str).unique().tolist())
        self.unique_locations.insert(0, "All Locations")
        
        print("Loading AI Model...")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

    def search(self, query_text, filters=None, top_k=5):
        filtered_df = self.df.copy()

        if filters:
            # Location Filter
            if 'location' in filters and filters['location'] and filters['location'] != "All Locations":
                filtered_df = filtered_df[filtered_df['location'] == filters['location']]
            
            # Work Type Filter
            if 'type' in filters and filters['type']:
                filtered_df = filtered_df[filtered_df['formatted_work_type'].isin(filters['type'])]
            
            # Salary Filter
            if 'min_salary' in filtered_df.columns and 'max_salary' in filtered_df.columns:
                if filters.get('salary_min', 0) > 0:
                    filtered_df = filtered_df[filtered_df['min_salary'] >= filters['salary_min']]
                
                if filters.get('salary_max', 0) > 0:
                    filtered_df = filtered_df[filtered_df['max_salary'] <= filters['salary_max']]

        if filtered_df.empty:
            return []

        valid_indices = filtered_df.index.tolist()
        filtered_embeddings = self.embeddings[valid_indices]

        query_vector = self.model.encode([query_text])
        scores = cosine_similarity(query_vector, filtered_embeddings)[0]
        
        sorted_indices = np.argsort(scores)[::-1][:top_k]
        
        results = []
        for idx in sorted_indices:
            row = filtered_df.iloc[idx]
            
            # CRITICAL FIX: Convert all numpy/pandas types to Python native types
            results.append({
                "job_id": str(row.get('job_id', 'N/A')),  # Convert to string
                "title": str(row.get('title', 'Unknown Role')),
                "company": str(row.get('company_name', 'Unknown Company')),
                "location": str(row.get('location', 'Remote')),
                "type": str(row.get('formatted_work_type', 'Full-time')),
                "description": str(row.get('description', '')),
                "score": float(scores[idx]),  # numpy.float64 -> Python float
                # CRITICAL: Convert numpy.int64 to Python int
                "min_salary": int(row.get('min_salary', 0)) if pd.notna(row.get('min_salary')) else 0,
                "max_salary": int(row.get('max_salary', 0)) if pd.notna(row.get('max_salary')) else 0,
                "currency": str(row.get('currency', 'IDR')),
                "period": str(row.get('pay_period', 'YEARLY'))
            })
            
        return results