from timeline_report import render_combined_report
if __name__ == "__main__":
    print(render_combined_report("test-frontend2.har", "test-backend2.csv", output_format="markdown", limit=100))
    