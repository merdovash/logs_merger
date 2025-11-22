
import json

def inspect_react_json():
    """Inspect the structure of the React JSON file."""
    with open('d:/har/parser/src/3/react.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
        if "timelineData" in data:
            print("timelineData keys:", data["timelineData"][0].keys())
            print("First timelineData:", data["timelineData"][0])

if __name__ == "__main__":
    inspect_react_json()
