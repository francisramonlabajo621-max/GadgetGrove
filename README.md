# Gadget Grove

Gadget Grove is a Flask + SQLite blog for sharing gadget reviews, teardown notes, and smart-home experiments.

## Local setup

```bash
python -m venv .venv
.venv\Scripts\activate  # or source .venv/bin/activate on mac/linux
pip install -r requirements.txt
set GADGET_GROVE_SECRET=dev-secret  # or export for mac/linux
python app.py
```

Visit http://127.0.0.1:5006 to explore the seeded demo content. Sign up for an account to add posts, edit your own entries, and leave comments.

## Deploying on PythonAnywhere

1. Upload or clone this folder to `/home/<username>/GadgetGrove`.
2. Create a virtualenv and install dependencies:

   ```bash
   python3.11 -m venv ~/.virtualenvs/gadgetgrove
   source ~/.virtualenvs/gadgetgrove/bin/activate
   pip install -r ~/GadgetGrove/requirements.txt
   ```

3. Ensure `/home/<username>/GadgetGrove/instance/gadget_blog.db` exists (allow the app to create it or upload a prebuilt copy).
4. In the PythonAnywhere Web tab, set:
   - Working directory: `/home/<username>/GadgetGrove`
   - Virtualenv: `/home/<username>/.virtualenvs/gadgetgrove`
   - Environment variable `GADGET_GROVE_SECRET`
5. Update `/var/www/<username>_pythonanywhere_com_wsgi.py`:

   ```python
   import os
   import sys
   from pathlib import Path

   os.environ.setdefault("GADGET_GROVE_SECRET", "choose-a-strong-secret")

   project_root = Path("/home/<username>/GadgetGrove")
   if str(project_root) not in sys.path:
       sys.path.insert(0, str(project_root))

   from app import app as application
   ```

6. Reload the web app and browse to your domain.

