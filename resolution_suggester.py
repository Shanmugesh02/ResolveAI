from sentence_transformers import SentenceTransformer, util
import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORICAL_CSV = os.path.join(BASE_DIR, "data", "historical_tickets.csv")
model = SentenceTransformer('all-MiniLM-L6-v2')


historical_issues = []
historical_resolutions = []
embeddings = None

if os.path.exists(HISTORICAL_CSV):
    df = pd.read_csv(HISTORICAL_CSV)
    historical_issues = df['issue_description'].tolist()
    historical_resolutions = df['resolution'].tolist()
    embeddings = model.encode(historical_issues, convert_to_tensor=True)  

def get_suggested_resolution(new_issue):
    if not historical_issues or embeddings is None:
        return "No historical data available"
    
    new_embedding = model.encode(new_issue, convert_to_tensor=True)
    cos_scores = util.pytorch_cos_sim(new_embedding, embeddings)[0]  
    best_match_idx = cos_scores.argmax().item()
    return historical_resolutions[best_match_idx]
