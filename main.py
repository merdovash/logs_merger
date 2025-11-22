from timeline_report import render_combined_report
if __name__ == "__main__":
    print(render_combined_report("./3/ui.har", "./3/backend.csv", react_file="./3/react.json", output_format="markdown", limit=100, idle_gap_ms=20000))
    