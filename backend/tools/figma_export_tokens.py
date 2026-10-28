import os
import sys
import json
import requests
from typing import Any, Dict, List

FIGMA_API_BASE = "https://api.figma.com/v1"

ACCESS_TOKEN = os.getenv("FIGMA_ACCESS_TOKEN")
FILE_KEY = os.getenv("FIGMA_FILE_KEY")
FRAME_NAME = os.getenv("FIGMA_TOKENS_FRAME_NAME", "TokensExport")

if not ACCESS_TOKEN or not FILE_KEY:
    print("[figma_export_tokens] ERROR: FIGMA_ACCESS_TOKEN or FIGMA_FILE_KEY not set", file=sys.stderr)
    sys.exit(1)

HEADERS = {
    "X-FIGMA-TOKEN": ACCESS_TOKEN
}

def fetch_file(file_key: str) -> Dict[str, Any]:
    url = f"{FIGMA_API_BASE}/files/{file_key}"
    resp = requests.get(url, headers=HEADERS, timeout=60)
    if not resp.ok:
        print(f"[figma_export_tokens] ERROR fetching file: {resp.status_code} {resp.text}", file=sys.stderr)
        resp.raise_for_status()
    return resp.json()

def walk_nodes(node: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = [node]
    for child in node.get("children", []) or []:
        out.extend(walk_nodes(child))
    return out

def find_frame(nodes: List[Dict[str, Any]], name: str) -> Dict[str, Any] | None:
    for n in nodes:
        if n.get("name") == name and n.get("type") in ("FRAME", "GROUP", "COMPONENT", "COMPONENT_SET"):
            return n
    return None

def find_first_text(node: Dict[str, Any]) -> Dict[str, Any] | None:
    if node.get("type") == "TEXT":
        return node
    for child in node.get("children", []) or []:
        found = find_first_text(child)
        if found:
            return found
    return None

def main():
    print(f"[figma_export_tokens] Fetching Figma file: {FILE_KEY}")
    data = fetch_file(FILE_KEY)
    document = data.get("document")
    if not document:
        print("[figma_export_tokens] ERROR: no 'document' in Figma response", file=sys.stderr)
        sys.exit(1)

    nodes = walk_nodes(document)
    frame = find_frame(nodes, FRAME_NAME)
    if not frame:
        print(f"[figma_export_tokens] ERROR: frame named '{FRAME_NAME}' not found", file=sys.stderr)
        sys.exit(1)

    text_node = find_first_text(frame)
    if not text_node:
        print(f"[figma_export_tokens] ERROR: no TEXT node found under frame '{FRAME_NAME}'", file=sys.stderr)
        sys.exit(1)

    characters = text_node.get("characters", "")
    if not characters.strip():
        print(f"[figma_export_tokens] ERROR: TEXT node under '{FRAME_NAME}' is empty", file=sys.stderr)
        sys.exit(1)

    try:
        tokens = json.loads(characters)
    except Exception as e:
        print(f"[figma_export_tokens] ERROR: failed to parse JSON from TEXT node: {e}", file=sys.stderr)
        sys.exit(1)

    # Ensure directories exist
    os.makedirs("backend/design", exist_ok=True)
    os.makedirs("ios/DesignSystem", exist_ok=True)

    backend_path = "backend/design/tokens.json"
    ios_path = "ios/DesignSystem/tokens.json"

    with open(backend_path, "w", encoding="utf-8") as f:
        json.dump(tokens, f, ensure_ascii=False, indent=2)
    with open(ios_path, "w", encoding="utf-8") as f:
        json.dump(tokens, f, ensure_ascii=False, indent=2)

    print(f"[figma_export_tokens] Wrote backend tokens → {backend_path}")
    print(f"[figma_export_tokens] Wrote iOS tokens → {ios_path}")
    print("[figma_export_tokens] DONE")

if __name__ == "__main__":
    main()
