from flask import Flask, request, render_template, send_from_directory, redirect, url_for, flash
import os
from werkzeug.utils import secure_filename
from datetime import datetime

from final_grant_review import extract_text, build_report

BASE_DIR = os.path.dirname(__file__)
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
REPORTS_FOLDER = os.path.join(BASE_DIR, 'reports')
ALLOWED_EXT = {'.docx', '.txt', '.md'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORTS_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['REPORTS_FOLDER'] = REPORTS_FOLDER
app.secret_key = os.environ.get('FLASK_SECRET', 'change-me')


def allowed_file(filename):
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXT


@app.route('/', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        sf424 = request.files.get('sf424')
        sf424a = request.files.get('sf424a')
        narrative = request.files.get('narrative')
        auto = request.form.get('auto') == 'on'

        if not (sf424 and sf424a and narrative):
            flash('Please upload all three files: SF-424, SF-424A, and Narrative')
            return redirect(request.url)

        for f in (sf424, sf424a, narrative):
            if not allowed_file(f.filename):
                flash(f'Unsupported file type: {f.filename}')
                return redirect(request.url)

        ts = datetime.utcnow().strftime('%Y%m%dT%H%M%S')
        sf424_name = secure_filename(f'{ts}_sf424_{sf424.filename}')
        sf424a_name = secure_filename(f'{ts}_sf424a_{sf424a.filename}')
        narrative_name = secure_filename(f'{ts}_narrative_{narrative.filename}')

        sf424_path = os.path.join(app.config['UPLOAD_FOLDER'], sf424_name)
        sf424a_path = os.path.join(app.config['UPLOAD_FOLDER'], sf424a_name)
        narrative_path = os.path.join(app.config['UPLOAD_FOLDER'], narrative_name)

        sf424.save(sf424_path)
        sf424a.save(sf424a_path)
        narrative.save(narrative_path)

        # Extract texts and build report; optionally call LLM if requested and configured
        llm_out = None
        if auto:
            try:
                import openai
                key = os.environ.get('OPENAI_API_KEY')
                if not key:
                    raise RuntimeError('OPENAI_API_KEY not set')
                openai.api_key = key
                sf424_text = extract_text(sf424_path)[:8000]
                sf424a_text = extract_text(sf424a_path)[:8000]
                narrative_text = extract_text(narrative_path)[:8000]
                prompt = ('You are a federal financial assistance expert. Perform the Final Grant Review analysis as described in the provided instructions. '\
                          '\n---SF424---\n' + sf424_text + '\n---SF424A---\n' + sf424a_text + '\n---NARRATIVE---\n' + narrative_text)
                resp = openai.ChatCompletion.create(model=request.form.get('model', 'gpt-4'), messages=[{'role':'system','content':'You are a concise federal grants reviewer.'},{'role':'user','content':prompt}], temperature=0)
                llm_out = resp['choices'][0]['message']['content']
            except Exception as e:
                llm_out = f'Automated analysis failed: {e}'

        # Build output report
        out_name = f'report_{ts}.docx'
        out_path = os.path.join(app.config['REPORTS_FOLDER'], out_name)

        sf424_text_full = extract_text(sf424_path)
        sf424a_text_full = extract_text(sf424a_path)
        narrative_text_full = extract_text(narrative_path)

        build_report(out_path, sf424_text_full, sf424a_text_full, narrative_text_full, llm_out)

        return redirect(url_for('download_report', filename=out_name))

    return render_template('upload.html')


@app.route('/reports/<path:filename>')
def download_report(filename):
    return send_from_directory(app.config['REPORTS_FOLDER'], filename, as_attachment=True)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
