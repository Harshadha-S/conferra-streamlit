# Conferra — Conference Management System

Streamlit implementation of the OOSE mini-project proposal.

## Features
- Participant registration and login
- PDF research-paper submission (up to 8 MB)
- Admin dashboard to verify or reject submissions
- Admin can create judge accounts
- Judges can download verified papers, score them (0–100), and add feedback
- Admin publishes final decisions: Selected, Average, or Rejected
- Participants track verification status, published results and average scores

## Run locally

Python 3.9+ recommended.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

The app automatically creates `conference.db` using Python's built-in SQLite support. No separate database server or database account is needed.

## Demo admin login

Email: `admin@conference.local`  
Password: `Admin@12345`

Change the demo password before using the app for a real event.

## Deploy on Streamlit Community Cloud

1. Extract the ZIP.
2. Create a GitHub repository and upload the contents of this folder.
3. Visit https://share.streamlit.io/ and sign in with GitHub.
4. Select **Create app**, choose your repository, branch and `app.py`.
5. Click **Deploy**.

No Vercel configuration, PostgreSQL URL, Neon account or external database setup is needed.

## Important storage note

SQLite is suitable for a mini-project demonstration and local development. Streamlit Community Cloud's local filesystem is not guaranteed to be permanent across rebuilds or redeployments. The app stores PDF files inside SQLite, so database size grows with uploads. For a real conference requiring durable records, connect managed database and file storage later.

## Workflow

Participant submits paper → Admin verifies → Judge evaluates → Admin publishes decision → Participant views result.


## Included demo paper

A ready-to-use PDF is stored in `sample_papers/demo_research_paper.pdf`.
On the participant submission page, choose **Use the included demo paper** to submit it,
or choose **Upload my own PDF** to select a different research paper.
