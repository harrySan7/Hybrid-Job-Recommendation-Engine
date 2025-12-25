# user_storage2.py - COMPLETELY FIXED VERSION

import json
import os
import datetime
import re
import bcrypt

# --- Configuration ---
PROFILE_DIR = "user_profiles"
USER_CREDENTIALS_FILE = "users.json" 

# CRITICAL FIX: Ensure directory exists at module load time
os.makedirs(PROFILE_DIR, exist_ok=True)

# --- AUTHENTICATION & CREDENTIAL MANAGEMENT ---

def _load_credentials():
    """Loads the central users.json file or returns an empty dict."""
    if os.path.exists(USER_CREDENTIALS_FILE):
        try:
            with open(USER_CREDENTIALS_FILE, "r", encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError:
            print(f"WARNING: {USER_CREDENTIALS_FILE} is corrupted, returning empty dict")
            return {}
    return {}

def _save_credentials(credentials):
    """Saves the central users.json file."""
    try:
        with open(USER_CREDENTIALS_FILE, "w", encoding='utf-8') as f:
            json.dump(credentials, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"ERROR saving credentials: {e}")
        return False

def is_valid_email(email):
    """Checks for a basic email pattern."""
    return re.match(r"[^@]+@[^@]+\.[^@]+", email) is not None

def register_user(email, password, username_key):
    """Registers a new user by hashing the password and saving credentials."""
    email = email.lower().strip()
    username_key = username_key.strip()

    if not is_valid_email(email):
        return False, "Invalid email format."
    if len(password) < 5:
        return False, "Password must be at least 5 characters."
    if not username_key:
        return False, "Username is required."
        
    credentials = _load_credentials()
    if email in credentials:
        return False, "Email already registered."

    # Hash the password
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    credentials[email] = {
        "password_hash": hashed_password,
        "username_key": username_key 
    }
    
    success = _save_credentials(credentials)
    if success:
        print(f"✓ Registration successful for {email} -> {username_key}")
        return True, "Registration successful."
    else:
        return False, "Failed to save credentials."

def verify_login(email, password):
    """Verifies email and password against stored credentials."""
    email = email.lower().strip()
    credentials = _load_credentials()
    
    if email not in credentials:
        return False, "Email not found."
    
    stored_hash = credentials[email]["password_hash"].encode('utf-8')
    
    if bcrypt.checkpw(password.encode('utf-8'), stored_hash):
        username_key = credentials[email]["username_key"]
        print(f"✓ Login successful: {email} -> {username_key}")
        return True, username_key
    else:
        return False, "Incorrect password."

# --- DATA PERSISTENCE FUNCTIONS ---

def _get_profile_path(username_key):
    """Generates the file path for a given username key."""
    if not username_key or not username_key.strip():
        print("ERROR: _get_profile_path called with empty username_key")
        return None
    
    # CRITICAL FIX: More aggressive sanitization
    username_key = username_key.strip()
    
    # Remove any non-alphanumeric except spaces, then replace spaces with underscores
    sanitized = re.sub(r'[^\w\s-]', '', username_key)
    sanitized = re.sub(r'[\s]+', '_', sanitized)
    sanitized = sanitized.lower()
    
    if not sanitized:
        print(f"ERROR: username_key '{username_key}' became empty after sanitization")
        return None
    
    path = os.path.join(PROFILE_DIR, f"{sanitized}.json")
    print(f"DEBUG: Profile path for '{username_key}' -> '{path}'")
    return path

def save_user_data(username_key, profile_data, matches_data, chat_history_data, filter_data, applied_jobs_data=None):
    """Saves ALL user data to the file identified by the username_key."""
    print(f"\n{'='*60}")
    print(f"SAVE_USER_DATA CALLED")
    print(f"{'='*60}")
    print(f"username_key: '{username_key}'")
    print(f"username_key type: {type(username_key)}")
    print(f"username_key == 'Guest': {username_key == 'Guest'}")
    print(f"username_key.strip() == 'Guest': {username_key.strip() == 'Guest' if username_key else 'N/A'}")
    
    if not username_key:
        print("ERROR: username_key is None or empty")
        return False
        
    username_key_stripped = username_key.strip()
    
    if not username_key_stripped or username_key_stripped == "Guest":
        print(f"BLOCKED: Guest mode detected (username: '{username_key}')")
        return False
    
    path = _get_profile_path(username_key_stripped)
    if not path:
        print("ERROR: Failed to generate profile path")
        return False

    data_to_save = {
        "last_saved": datetime.datetime.now().isoformat(),
        "user_profile": profile_data if profile_data else {},
        "job_matches": matches_data if matches_data else [],
        "chat_history": chat_history_data if chat_history_data else {},
        "search_filters": filter_data if filter_data else {},
        "applied_jobs": applied_jobs_data if applied_jobs_data is not None else []
    }
    
    print(f"Data to save:")
    print(f"  - Profile keys: {list(data_to_save['user_profile'].keys())}")
    print(f"  - Job matches: {len(data_to_save['job_matches'])} items")
    print(f"  - Applied jobs: {len(data_to_save['applied_jobs'])} items")
    print(f"  - Chat history: {len(data_to_save['chat_history'])} conversations")

    try:
        # Ensure directory exists
        os.makedirs(PROFILE_DIR, exist_ok=True)
        
        # CRITICAL FIX: Use custom JSON encoder to handle numpy types
        class NumpyEncoder(json.JSONEncoder):
            def default(self, obj):
                if hasattr(obj, 'item'):  # numpy types have .item() method
                    return obj.item()
                if hasattr(obj, 'tolist'):  # numpy arrays
                    return obj.tolist()
                return super().default(obj)
        
        # Write the file with custom encoder
        with open(path, "w", encoding='utf-8') as f:
            json.dump(data_to_save, f, indent=4, ensure_ascii=False, cls=NumpyEncoder)
        
        # Verify the file was written
        if not os.path.exists(path):
            print(f"ERROR: File does not exist after write: {path}")
            return False
            
        file_size = os.path.getsize(path)
        if file_size == 0:
            print(f"ERROR: File is empty after write: {path}")
            return False
        
        print(f"✓ SUCCESS: Saved {file_size} bytes to {path}")
        return True
            
    except PermissionError as e:
        print(f"ERROR: Permission denied writing to {path}: {e}")
        return False
    except Exception as e:
        print(f"ERROR saving data for {username_key}: {e}")
        import traceback
        traceback.print_exc()
        return False

def load_user_data(username_key):
    """Loads ALL user data from the file identified by the username_key."""
    print(f"\n{'='*60}")
    print(f"LOAD_USER_DATA CALLED")
    print(f"{'='*60}")
    print(f"username_key: '{username_key}'")
    
    if not username_key:
        print("ERROR: username_key is None or empty")
        return None

    path = _get_profile_path(username_key.strip())
    if not path:
        print("ERROR: Failed to generate profile path")
        return None
        
    print(f"Looking for file: {path}")
    print(f"File exists: {os.path.exists(path)}")
    
    if not os.path.exists(path):
        print(f"INFO: No profile file found for {username_key}")
        return None

    try:
        with open(path, "r", encoding='utf-8') as f:
            data = json.load(f)
            
        # Ensure all expected keys exist with proper defaults
        loaded_data = {
            'last_saved': data.get('last_saved', datetime.datetime.now().isoformat()),
            'user_profile': data.get('user_profile', {}),
            'job_matches': data.get('job_matches', []),
            'chat_history': data.get('chat_history', {}),
            'search_filters': data.get('search_filters', {
                'location': 'All Locations',
                'type': [],
                'salary_min': 0,
                'salary_max': 0
            }),
            'applied_jobs': data.get('applied_jobs', [])
        }
        
        print(f"✓ SUCCESS: Loaded data:")
        print(f"  - Profile: {loaded_data['user_profile'].get('name', 'N/A')}")
        print(f"  - Applied jobs: {len(loaded_data['applied_jobs'])} items")
        print(f"  - Job matches: {len(loaded_data['job_matches'])} items")
        
        return loaded_data
            
    except json.JSONDecodeError as e:
        print(f"ERROR: JSON decode error for {username_key}: {e}")
        return None
    except Exception as e:
        print(f"ERROR loading data for {username_key}: {e}")
        import traceback
        traceback.print_exc()
        return None

def check_profile_exists(username_key):
    """Checks if a profile file exists for the given username key."""
    if not username_key:
        return False
    path = _get_profile_path(username_key.strip())
    exists = path and os.path.exists(path)
    print(f"check_profile_exists('{username_key}'): {exists}")
    return exists

def list_all_profiles():
    """Debug function to list all saved profiles."""
    print(f"\n{'='*60}")
    print(f"ALL SAVED PROFILES")
    print(f"{'='*60}")
    
    if not os.path.exists(PROFILE_DIR):
        print(f"Directory {PROFILE_DIR} does not exist")
        return []
    
    files = [f for f in os.listdir(PROFILE_DIR) if f.endswith('.json')]
    
    if not files:
        print("No profile files found")
        return []
    
    for filename in files:
        filepath = os.path.join(PROFILE_DIR, filename)
        size = os.path.getsize(filepath)
        print(f"  - {filename} ({size} bytes)")
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                profile = data.get('user_profile', {})
                applied = data.get('applied_jobs', [])
                print(f"    Name: {profile.get('name', 'N/A')}")
                print(f"    Applied jobs: {len(applied)}")
        except Exception as e:
            print(f"    ERROR reading file: {e}")
    
    print(f"{'='*60}\n")
    return files