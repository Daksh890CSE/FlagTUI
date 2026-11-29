import os
import httpx
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("FLAGSMITH_URL", "http://localhost:8000/api/v1")
TOKEN = os.getenv("FLAGSMITH_API_TOKEN")

headers = {
    "Authorization": f"Api-Key {TOKEN}",
    "Content-Type": "application/json",
}

with httpx.Client(base_url=BASE_URL, headers=headers, timeout=10.0) as client:

    projects = client.get("/projects/").json()
    project = projects[0]
    print(f"Connected to Project: {project['name']} (ID: {project['id']})")

    envs = client.get(f"/projects/{project['id']}/environments/").json()
    dev_env = next(e for e in envs if e["name"] == "Development")
    env_key = dev_env["api_key"]
    print(f"Found Environment: {dev_env['name']} (Key: {env_key[:10]}...)")

    states_resp = client.get(f"/environments/{env_key}/featurestates/").json()
    states = states_resp.get("results", states_resp)

    features_resp = client.get(f"/projects/{project['id']}/features/").json()
    features = features_resp.get("results", features_resp)
    name_map = {f["id"]: f["name"] for f in features}

    print("\nCurrent Flags:")
    target_state = None
    for s in states:
        fname = name_map.get(s["feature"], f"Feature #{s['feature']}")
        print(f" - {fname}: enabled={s['enabled']}, value={s['feature_state_value']}")
        if fname == "ai_assistant":
            target_state = s

    if target_state:
        new_status = not target_state["enabled"]
        patch_resp = client.patch(
            f"/environments/{env_key}/featurestates/{target_state['id']}/",
            json={"enabled": new_status},
        )
        patch_resp.raise_for_status()
        print(f"\nSuccess! Toggled 'ai_assistant' -> enabled={new_status}")