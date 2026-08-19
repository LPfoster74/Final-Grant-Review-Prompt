# Final Grant Review — CLI

This tool converts the `Final Grant Review Prompt` into a runnable CLI that:
- Extracts text from the SF-424, SF-424A, and Project Narrative (supports `.docx`, `.txt`, `.md`)
- Builds a Word report template containing the required output sections
- Optionally calls an OpenAI LLM (`--auto`) to produce an automated analysis when `OPENAI_API_KEY` is set

Usage example:
```bash
python final_grant_review.py --sf424 "SF424.docx" --sf424a "SF424A.docx" --narrative "narrative.docx" --output review.docx
```

For automated LLM analysis (optional):
```bash
export OPENAI_API_KEY=sk-...
python final_grant_review.py --sf424 SF424.docx --sf424a SF424A.docx --narrative narrative.docx --output review.docx --auto --model gpt-4
```

Install dependencies:
```bash
pip install -r requirements.txt
```

Notes:
- The script does not attempt to parse PDF or proprietary binary formats; convert them to `.docx` or `.txt` first.
- The generated report is a template. Use `--auto` to attempt an LLM-driven analysis (results should be reviewed before relying on them).

Web dashboard:

Start the Flask dashboard for file uploads:
```bash
python app.py
```
Then open http://127.0.0.1:5000 in your browser and upload the three required files.

