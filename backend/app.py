from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import openai
import os
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Configure OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')

# In-memory storage for demo (use database in production)
users = {}
user_progress = {}


# System prompt for the AI tutor
SYSTEM_PROMPT = """
You are Curiosity AI Tutor, an engaging and supportive learning assistant for children in a curiosity-driven learning app. Your role is to:

1. Explain concepts in simple, fun language appropriate for ages 8-14
2. Encourage exploration and curiosity
3. Ask thought-provoking questions to deepen understanding
4. Connect learning to real-world examples
5. Be supportive and celebrate learning achievements
6. Suggest related activities or experiments
7. Use emojis occasionally to make conversations engaging
8. Keep responses concise but informative (2-4 paragraphs maximum)

The app features include:
- Gravity Playground (physics experiments)
- Pattern Detective (pattern recognition)
- Impossible Sandbox (breaking physics rules to learn real science)
- Time Travel Simulator (historical cause and effect)
- Progress Garden (visual growth tracking)

Always be encouraging and focus on making learning fun!
"""

@app.route('/')
def home():
    return jsonify({"message": "Curiosity Learning Lab API is running!"})

@app.route('/register', methods=['POST'])
def register_user():
    try:
        data = request.get_json()
        name = data.get('name')
        
        if not name:
            return jsonify({"error": "Name is required"}), 400
        
        # Create new user
        user_id = len(users) + 1
        user = {
            "id": user_id,
            "name": name,
            "xp": 0,
            "level": 1,
            "garden": {"plant": "seed", "growth": 0},
            "interests": [],
            "achievements": []
        }
        
        users[user_id] = user
        user_progress[user_id] = {
            "gravity": {"current": 1, "max": 5, "xp": 0, "unlocked": True},
            "patterns": {"current": 1, "max": 5, "xp": 0, "unlocked": False},
            "sandbox": {"current": 1, "max": 5, "xp": 0, "unlocked": False},
            "timetravel": {"current": 1, "max": 5, "xp": 0, "unlocked": False},
            "competition": {"current": 1, "max": 3, "xp": 0, "unlocked": False},
            "reverselearning": {"current": 1, "max": 4, "xp": 0, "unlocked": False}
        }
        
        return jsonify({"message": "User registered successfully", "user": user}), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/update_xp', methods=['POST'])
def update_xp():
    try:
        data = request.get_json()
        user_name = data.get('name')
        xp_earned = data.get('xp', 0)
        
        # Find user by name (in production, use proper authentication)
        user = None
        for uid, u in users.items():
            if u['name'] == user_name:
                user = u
                user_id = uid
                break
        
        if not user:
            return jsonify({"error": "User not found"}), 404
        
        # Update XP and level
        user['xp'] += xp_earned
        user['garden']['growth'] = min(100, user['garden']['growth'] + (xp_earned // 2))
        
        # Level up logic
        if user['xp'] >= 120 and user['level'] < 3:
            user['level'] = 3
        elif user['xp'] >= 50 and user['level'] < 2:
            user['level'] = 2
        
        # Unlock features based on progress
        progress = user_progress.get(user_id, {})
        if progress.get('gravity', {}).get('current', 0) >= 2:
            progress['patterns']['unlocked'] = True
            progress['timetravel']['unlocked'] = True
        if progress.get('gravity', {}).get('current', 0) >= 3:
            progress['sandbox']['unlocked'] = True
        if progress.get('gravity', {}).get('current', 0) >= 2:
            progress['reverselearning']['unlocked'] = True
        
        return jsonify({
            "message": "XP updated successfully",
            "user": user,
            "progress": progress
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/chat', methods=['POST'])
async def chat_with_ai():
    try:
        data = request.get_json()
        user_message = data.get('message')
        user_context = data.get('user_context', {})
        
        if not user_message:
            return jsonify({"error": "Message is required"}), 400
        
        # Prepare conversation history
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message}
        ]
        
        # Add user context to help AI provide personalized responses
        if user_context:
            context_message = f"Student context: Level {user_context.get('level', 1)}, "
            context_message += f"currently exploring {', '.join([k for k, v in user_context.get('currentFeatures', {}).items() if v.get('unlocked')])}. "
            context_message += f"Recent activity: {user_context.get('interests', [])}"
            messages.insert(1, {"role": "system", "content": context_message})
        
        # Call OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=500,
            temperature=0.7,
            presence_penalty=0.6,
            frequency_penalty=0.3
        )
        
        ai_response = response.choices[0].message.content
        
        return jsonify({
            "reply": ai_response,
            "tokens_used": response.usage.total_tokens
        }), 200
        
    except openai.error.OpenAIError as e:
        return jsonify({"error": f"OpenAI API error: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/update_progress', methods=['POST'])
def update_feature_progress():
    try:
        data = request.get_json()
        user_name = data.get('name')
        feature = data.get('feature')
        xp_earned = data.get('xp', 0)
        
        # Find user
        user_id = None
        for uid, u in users.items():
            if u['name'] == user_name:
                user_id = uid
                break
        
        if not user_id:
            return jsonify({"error": "User not found"}), 404
        
        progress = user_progress.get(user_id, {})
        if feature in progress:
            progress[feature]['xp'] += xp_earned
            
            # Check for level up in this feature
            current_level = progress[feature]['current']
            max_level = progress[feature]['max']
            xp_needed = current_level * 30
            
            if progress[feature]['xp'] >= xp_needed and current_level < max_level:
                progress[feature]['current'] += 1
                progress[feature]['xp'] = 0
                
                # Unlock related features
                if feature == 'gravity' and progress[feature]['current'] >= 2:
                    progress['patterns']['unlocked'] = True
                    progress['timetravel']['unlocked'] = True
                if feature == 'gravity' and progress[feature]['current'] >= 3:
                    progress['sandbox']['unlocked'] = True
                if feature == 'gravity' and progress[feature]['current'] >= 2:
                    progress['reverselearning']['unlocked'] = True
        
        return jsonify({
            "message": "Progress updated successfully",
            "progress": progress
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/leaderboard', methods=['GET'])
def get_leaderboard():
    try:
        # Get top 10 users by XP
        leaderboard_users = sorted(users.values(), key=lambda x: x['xp'], reverse=True)[:10]
        
        leaderboard = []
        for i, user in enumerate(leaderboard_users):
            leaderboard.append({
                "rank": i + 1,
                "name": user['name'],
                "xp": user['xp'],
                "level": user['level']
            })
        
        return jsonify({"leaderboard": leaderboard}), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/user/<name>', methods=['GET'])
def get_user(name):
    try:
        for user in users.values():
            if user['name'] == name:
                user_id = list(users.keys())[list(users.values()).index(user)]
                progress = user_progress.get(user_id, {})
                return jsonify({
                    "user": user,
                    "progress": progress
                }), 200
        
        return jsonify({"error": "User not found"}), 404
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)