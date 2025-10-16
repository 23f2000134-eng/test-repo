from flask import Flask, request, jsonify
from dotenv import load_dotenv
import os, uuid, subprocess, json
from deploy_helper import create_and_push_repo

load_dotenv()
SECRET = os.getenv("SECRET")
USERNAME = os.getenv("GIT_USERNAME")
EMAIL = os.getenv("EMAIL")

app = Flask(__name__)

@app.route("/api-endpoint", methods=["POST"])
def api_endpoint():
    data = request.get_json(force=True)
    
    # 1. Verify secret
    if data.get("secret") != SECRET:
        return jsonify({"error": "invalid secret"}), 403

    # 2. Parse fields
    task = data.get("task", f"task-{uuid.uuid4().hex[:6]}")
    brief = data.get("brief", "No brief")
    round_num = data.get("round", 1)
    nonce = data.get("nonce", "")
    eval_url = data.get("evaluation_url")

    repo_name = f"{task}-round{round_num}"

    # 3. Build minimal app files
    os.makedirs(repo_name, exist_ok=True)
    with open(os.path.join(repo_name, "index.html"), "w", encoding="utf-8") as f:
        f.write(f"<!doctype html><html><body><h1>{brief}</h1><p>Round {round_num}</p></body></html>")

    with open(os.path.join(repo_name, "README.md"), "w", encoding="utf-8") as f:
        f.write(f"# {task}\n\nBrief: {brief}\n")

    with open(os.path.join(repo_name, "LICENSE"), "w", encoding="utf-8") as f:
        f.write("MIT License\n")

    # 4. Commit & push using deploy_helper
    try:
        pages_url = create_and_push_repo(repo_name, USERNAME)
    except Exception as e:
        return jsonify({"error": f"git/gh error: {str(e)}"}), 500

    # 5. Get commit SHA
    commit_sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_name, capture_output=True, text=True).stdout.strip()

    # 6. Notify evaluation_url (if provided)
    payload = {
        "email": EMAIL,
        "task": task,
        "round": round_num,
        "nonce": nonce,
        "repo_url": f"https://github.com/{USERNAME}/{repo_name}",
        "commit_sha": commit_sha,
        "pages_url": pages_url
    }

    if eval_url:
        import requests, time
        delay = 1
        for attempt in range(4):
            try:
                r = requests.post(eval_url, json=payload, headers={"Content-Type": "application/json"}, timeout=10)
                if r.status_code == 200:
                    break
            except Exception:
                pass
            time.sleep(delay)
            delay *= 2

    return jsonify({"status": "ok", "payload": payload}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
