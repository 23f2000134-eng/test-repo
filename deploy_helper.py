import os, subprocess

def run(cmd, cwd=None, check=False):
    print("RUN:", cmd)
    return subprocess.run(cmd, cwd=cwd, shell=False, check=check)

def create_and_push_repo(repo_name, username):
    # initialize git, commit, create repo via gh, push
    run(["git", "init"], cwd=repo_name)
    run(["git", "add", "."], cwd=repo_name)
    run(["git", "commit", "-m", "Initial commit"], cwd=repo_name)
    run(["gh", "repo", "create", f"{username}/{repo_name}", "--public", "--source", repo_name, "--remote", "origin", "--push"], check=True)
    pages_url = f"https://{username}.github.io/{repo_name}/"
    return pages_url
