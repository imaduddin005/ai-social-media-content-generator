# AI Social Media Content Generator

Social Studio is a Streamlit workspace for creating and organizing social media content. It is designed as a portfolio demonstration for a social media internship.

## Features

- **Dashboard:** activity counts, recent content and navigation.
- **Content Generator:** platform specific titles, captions, hashtags, calls to action and alternative captions.
- **Post Ideas:** ten ideas for a business category.
- **Hashtag Generator:** tags based on topic, industry and platform.
- **Content Calendar:** seven daily entries across selected platforms.
- **Saved Content:** save, review, filter, download and delete items.
- Instagram, Facebook, LinkedIn and X (Twitter); English and Urdu; five content tones.
- Copy text using the copy icon on text boxes. Download each result as a Markdown file.

## Technology and architecture

Streamlit provides the browser interface. Python validates inputs and calls Groq or OpenAI when a key is configured. Without a key, deterministic examples provide an explicitly labeled demo mode. SQLite stores generated items, their inputs, source mode, timestamps and saved status.

```text
app.py                 Streamlit pages and interactions
content_engine.py      Validation, demo examples, AI calls and formatting
demo_ideas.py          Curated offline post ideas
database.py            SQLite storage and saved content operations
tests/test_core.py     Offline tests
tests/test_ui.py       Streamlit demo workflow tests
requirements.txt       Python dependencies
.env.example           Local configuration template
.streamlit/config.toml Interface theme
```

The interface calls the generator, then stores successful results in SQLite. Saving marks an item for the library; deleting it removes the record. The default database is `data/content.db`, created on first run.

## Run locally

Install Python 3.12, then open a terminal in the project folder.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS or Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n .env.example .env
.venv/bin/python -m streamlit run app.py
```

Open the local address printed by Streamlit. Stop the app with Ctrl+C. Leave the API key empty to explore demo mode.

## Configure Groq or OpenAI

Edit the local `.env` file and set `GROQ_API_KEY` to your own Groq key. The default Groq model is `openai/gpt-oss-20b`. You can change it with `GROQ_MODEL`. Alternatively, set `OPENAI_API_KEY` and optionally `OPENAI_MODEL` to use OpenAI. Groq takes precedence when both keys are set. Restart the app after changing the file. API calls may incur charges. The sidebar shows the active provider and lets you select demo mode.

The API receives the form inputs and returns a JSON object. The app checks the returned fields before storing the result. Connection, quota and API errors are shown in the interface. Never commit your key or share your `.env` file.

## Test the application

Run the offline tests from the project folder:

```powershell
python -m unittest discover -s tests -v
```

For a browser check:

1. Start without a key and confirm the sidebar says Demo mode. Check the dashboard counts and navigation.
2. In Content Generator, submit empty fields to check validation. Fill them in, select a platform, tone and language, and generate. Copy the caption and hashtags, download the file, and save the result.
3. Generate Post Ideas and confirm there are ten. Generate hashtags for a different platform. Create a calendar with one or more platforms and check all seven days.
4. Open Saved Content, use the type filter, download an item, then delete it. Refresh and confirm it is gone.
5. If you have a key, restart in AI mode and generate a result. Check that an invalid key produces an error without saving a result.

The offline tests cover demo outputs, validation and the SQLite save/delete lifecycle. Live API checks require your own valid key and network access.

## Upload to GitHub

Create an empty repository on GitHub. From the project folder, run the following, replacing the repository address with your own:

```bash
git init
git add app.py content_engine.py demo_ideas.py database.py tests requirements.txt README.md .gitignore .env.example .streamlit/config.toml
git commit -m "Build social media content studio"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Check `git status` before committing. The ignore rules exclude local secrets and database files.

## Deploy with Streamlit Community Cloud

1. Push the project to GitHub as above.
2. In Streamlit Community Cloud, create an app from your repository, choose the branch and set the entry point to `app.py`. Select Python 3.12 if available.
3. For live AI, open the app's advanced settings and add this secret:

   ```toml
   GROQ_API_KEY = "your-key-here"
   ```

   Omit the secret for demo mode. Keep keys out of GitHub.
4. Deploy and open the URL provided by Streamlit. Test the generator and library again on the hosted app.

SQLite is appropriate for a small demonstration. The hosted filesystem may reset on redeployment or restart, and visitors share the same database. Use a persistent database and authentication before storing private user content in a production service. Set `SOCIAL_CONTENT_DB` to use another writable SQLite path locally.

No live URL is included until the app is deployed from your GitHub and Streamlit accounts.
