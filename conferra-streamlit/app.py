import streamlit as st
import sqlite3, hashlib, secrets, hmac
from pathlib import Path
from datetime import datetime

DB = Path(__file__).parent / "conference.db"
MAX_PDF = 8 * 1024 * 1024

st.set_page_config(page_title="Conferra | Conference Management", page_icon="🎓", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
.stApp{background:#f5f6f1;color:#17272d}.block-container{max-width:1180px;padding-top:2rem}
h1,h2,h3{font-family:Manrope,sans-serif!important;letter-spacing:-.7px}
.hero{background:#1b3033;color:white;padding:3rem;border-radius:14px;margin:1rem 0 1.5rem}
.hero small{color:#c8f169;letter-spacing:2px;font-weight:700}.hero h1{color:white;font-size:clamp(2.8rem,6vw,4.5rem);line-height:1.05}
.hero h1 span{color:#c8f169}.hero p{color:#c3cec7;max-width:650px;line-height:1.8}
.metric{background:white;border:1px solid #e5e9e1;border-radius:10px;padding:1rem 1.2rem;min-height:108px}
.metric-label{font-size:10px;letter-spacing:1.2px;color:#7c8982;font-weight:700}.metric-value{font:800 2rem Manrope;margin:.35rem 0;color:#1b3033}
.metric-note{font-size:11px;color:#89958f}.kicker{font-size:10px;letter-spacing:1.7px;color:#80964d;font-weight:700}
.status{display:inline-block;padding:5px 9px;border-radius:4px;background:#eef1ed;color:#66746d;font-size:10px;font-weight:700}
.status-pending{background:#fff2dc;color:#9d742a}.status-verified,.status-selected{background:#edf5df;color:#628237}
.status-rejected{background:#ffede8;color:#a75d49}.status-average{background:#edf0ff;color:#5c6da1}
div.stButton>button,div.stFormSubmitButton>button{background:#c8f169;color:#1b3033;border:1px solid #c8f169;border-radius:7px;font-weight:700}
[data-testid="stSidebar"]{background:#1b3033}[data-testid="stSidebar"] *{color:#edf3e9}
[data-testid="stSidebar"] div.stButton>button{background:#c8f169;color:#1b3033}
div[data-testid="stFileUploader"]{background:#fafcf7;border:1px dashed #bdcba9;padding:1rem;border-radius:8px}
</style>
""", unsafe_allow_html=True)

def db():
    c=sqlite3.connect(DB,check_same_thread=False)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def stamp(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def hashpw(pw):
    salt=secrets.token_hex(16)
    h=hashlib.pbkdf2_hmac("sha256",pw.encode(),salt.encode(),220000).hex()
    return salt+"$"+h
def checkpw(pw,stored):
    try:
        salt,digest=stored.split("$",1)
        actual=hashlib.pbkdf2_hmac("sha256",pw.encode(),salt.encode(),220000).hex()
        return hmac.compare_digest(actual,digest)
    except Exception: return False

def run(sql,args=(),one=False):
    with db() as c:
        cur=c.execute(sql,args)
        rows=cur.fetchall()
        return (rows[0] if rows else None) if one else rows
def write(sql,args=()):
    with db() as c:
        cur=c.execute(sql,args)
        return cur.lastrowid

def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE COLLATE NOCASE NOT NULL,
          password TEXT NOT NULL,role TEXT NOT NULL,institution TEXT DEFAULT '',department TEXT DEFAULT '',
          phone TEXT DEFAULT '',created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS papers(
          id INTEGER PRIMARY KEY,code TEXT UNIQUE NOT NULL,title TEXT NOT NULL,abstract TEXT NOT NULL,
          subject TEXT NOT NULL,filename TEXT NOT NULL,pdf BLOB NOT NULL,
          participant_id INTEGER NOT NULL REFERENCES users(id),verification TEXT DEFAULT 'Pending',
          result TEXT DEFAULT 'Pending',admin_note TEXT DEFAULT '',published INTEGER DEFAULT 0,created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reviews(
          id INTEGER PRIMARY KEY,paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
          judge_id INTEGER NOT NULL REFERENCES users(id),score INTEGER NOT NULL,feedback TEXT NOT NULL,
          created TEXT NOT NULL,updated TEXT NOT NULL,UNIQUE(paper_id,judge_id));
        """)
        if not c.execute("SELECT id FROM users WHERE email='admin@conference.local'").fetchone():
            c.execute("INSERT INTO users(name,email,password,role,created) VALUES(?,?,?,?,?)",
                      ("Conference Administrator","admin@conference.local",hashpw("Admin@12345"),"admin",stamp()))
init()

def getuser(uid): return run("SELECT * FROM users WHERE id=?",(uid,),True)
def getpaper(pid):
    return run("""SELECT p.*,u.name participant_name,u.email participant_email FROM papers p
                  JOIN users u ON u.id=p.participant_id WHERE p.id=?""",(pid,),True)
def reviews(pid):
    return run("""SELECT r.*,u.name judge_name FROM reviews r JOIN users u ON u.id=r.judge_id
                  WHERE r.paper_id=? ORDER BY r.created DESC""",(pid,))
def score(pid):
    r=run("SELECT AVG(score) av,COUNT(*) n FROM reviews WHERE paper_id=?",(pid,),True)
    return (round(r["av"],1) if r["av"] is not None else None,r["n"])
def badge(s):
    st.markdown(f'<span class="status status-{s.lower()}">{s}</span>',unsafe_allow_html=True)
def metric(label,value,note):
    st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',unsafe_allow_html=True)
def paper_info(p,show_reviews=False):
    av,n=score(p["id"])
    st.markdown("### "+p["title"])
    st.caption(f'{p["code"]} · {p["subject"]} · {p["created"]}')
    st.markdown("**Abstract**")
    st.write(p["abstract"])
    st.download_button("⬇ Download PDF",bytes(p["pdf"]),p["filename"],"application/pdf",key=f'dl{p["id"]}')
    a,b,c=st.columns(3)
    with a: st.caption("VERIFICATION"); badge(p["verification"])
    with b: st.caption("FINAL RESULT"); badge(p["result"] if p["published"] else "Pending")
    with c: st.caption("AVERAGE SCORE"); st.write(f"{av}/100 ({n} reviews)" if av is not None else "—")
    if p["admin_note"]: st.info("Admin note: "+p["admin_note"])
    if show_reviews or p["published"]:
        for r in reviews(p["id"]):
            with st.container(border=True):
                st.write(f'**{r["judge_name"]}** · {r["score"]}/100')
                st.write(r["feedback"])

if "uid" not in st.session_state: st.session_state.uid=None
if "page" not in st.session_state: st.session_state.page="Home"
user=getuser(st.session_state.uid) if st.session_state.uid else None
def go(page):
    st.session_state.page=page
    st.rerun()

with st.sidebar:
    st.markdown("## 🎓 Conferra")
    st.caption("CONFERENCE MANAGEMENT SYSTEM")
    st.divider()
    if user:
        st.write("Signed in as **"+user["name"]+"**")
        st.caption(user["role"].upper())
        options={"participant":["Dashboard","Submit a paper"],"admin":["Dashboard","Manage judges"],"judge":["Dashboard"]}
        for page in options[user["role"]]:
            if st.button(page,use_container_width=True,key="nav"+page): go(page)
        st.divider()
        if st.button("Sign out",use_container_width=True):
            st.session_state.uid=None; st.session_state.page="Home"; st.rerun()
    else:
        for page in ["Home","Sign in","Register"]:
            if st.button(page,use_container_width=True,key="public"+page): go(page)
    st.divider()
    st.caption("OOSE MINI PROJECT · 2026")

# Public screens
if not user:
    if st.session_state.page=="Home":
        st.markdown('<div class="hero"><small>RESEARCH · REVIEW · RECOGNITION</small><h1>Good ideas<br>deserve a <span>stage.</span></h1><p>One organised space for research submissions, thoughtful peer review, and conference decisions. From first upload to final recognition.</p></div>',unsafe_allow_html=True)
        cols=st.columns(4)
        for col,(num,title,desc) in zip(cols,[("01","Submit","Share your research paper."),("02","Verify","Admin checks submissions."),("03","Evaluate","Judges score and review papers."),("04","Announce","Final decisions reach participants.")]):
            with col:
                with st.container(border=True):
                    st.caption(num); st.subheader(title); st.caption(desc)
        a,b=st.columns(2)
        with a:
            if st.button("Create participant account →",use_container_width=True): go("Register")
        with b:
            if st.button("Sign in →",use_container_width=True): go("Sign in")
    elif st.session_state.page=="Register":
        st.markdown('<div class="kicker">PARTICIPANT REGISTRATION</div>',unsafe_allow_html=True)
        st.title("Create your account")
        with st.form("register"):
            name=st.text_input("Full name"); email=st.text_input("Email")
            a,b=st.columns(2)
            with a: institution=st.text_input("Institution")
            with b: department=st.text_input("Department")
            phone=st.text_input("Phone (optional)")
            pw=st.text_input("Password",type="password"); confirm=st.text_input("Confirm password",type="password")
            ok=st.form_submit_button("Create account")
        if ok:
            if not name.strip() or not email.strip() or not pw: st.error("Name, email and password are required.")
            elif len(pw)<8: st.error("Password must have at least 8 characters.")
            elif pw!=confirm: st.error("Passwords do not match.")
            elif run("SELECT id FROM users WHERE email=?",(email.strip(),),True): st.error("Email already registered.")
            else:
                uid=write("INSERT INTO users(name,email,password,role,institution,department,phone,created) VALUES(?,?,?,?,?,?,?,?)",
                          (name.strip(),email.strip().lower(),hashpw(pw),"participant",institution,department,phone,stamp()))
                st.session_state.uid=uid; st.session_state.page="Dashboard"; st.rerun()
    elif st.session_state.page=="Sign in":
        st.markdown('<div class="kicker">ACCOUNT ACCESS</div>',unsafe_allow_html=True)
        st.title("Welcome back")
        with st.form("login"):
            email=st.text_input("Email"); pw=st.text_input("Password",type="password")
            ok=st.form_submit_button("Sign in")
        if ok:
            u=run("SELECT * FROM users WHERE email=?",(email.strip(),),True)
            if u and checkpw(pw,u["password"]):
                st.session_state.uid=u["id"]; st.session_state.page="Dashboard"; st.rerun()
            else: st.error("Invalid email or password.")
        st.info("Demo admin: admin@conference.local  |  Password: Admin@12345")

# Participant pages
elif user["role"]=="participant":
    if st.session_state.page=="Submit a paper":
        st.markdown('<div class="kicker">NEW RESEARCH SUBMISSION</div>',unsafe_allow_html=True)
        st.title("Share your work.")
        with st.form("submitpaper",clear_on_submit=True):
            title=st.text_input("Paper title")
            subject=st.selectbox("Subject",["Computer Science","Data Science & AI","Information Technology","Mathematics","Engineering","Thermodynamics","Technology","Other"])
            abstract=st.text_area("Abstract",height=150)
            paper_source=st.radio("Choose your paper",["Use the included demo paper","Upload my own PDF"],horizontal=True)
            pdf=st.file_uploader("Your research paper PDF · Maximum 8 MB",type=["pdf"]) if paper_source=="Upload my own PDF" else None
            if paper_source=="Use the included demo paper":
                demo_path=Path(__file__).parent / "sample_papers" / "demo_research_paper.pdf"
                st.info("A demo research paper is already included with this project. It will be attached when you submit.")
            agree=st.checkbox("I confirm these details are accurate and I have the right to submit this work.")
            ok=st.form_submit_button("Submit research paper")
        if ok:
            demo_path=Path(__file__).parent / "sample_papers" / "demo_research_paper.pdf"
            if paper_source=="Use the included demo paper" and demo_path.exists():
                pdf_bytes=demo_path.read_bytes()
                pdf_name="demo_research_paper.pdf"
            elif paper_source=="Upload my own PDF" and pdf is not None:
                pdf_bytes=pdf.getvalue()
                pdf_name=pdf.name
            else:
                pdf_bytes=None
                pdf_name=None
            if not title.strip() or len(abstract.strip())<40 or pdf_bytes is None: st.error("Complete all fields and choose a PDF.")
            elif not agree: st.error("Please confirm the submission declaration.")
            elif not pdf_bytes.startswith(b"%PDF"): st.error("This does not appear to be a valid PDF.")
            elif len(pdf_bytes)>MAX_PDF: st.error("PDF must be 8 MB or smaller.")
            else:
                code="CMS-"+secrets.token_hex(3).upper()
                write("INSERT INTO papers(code,title,abstract,subject,filename,pdf,participant_id,created) VALUES(?,?,?,?,?,?,?,?)",
                      (code,title.strip(),abstract.strip(),subject,pdf_name,sqlite3.Binary(pdf_bytes),user["id"],stamp()))
                st.success("Paper submitted. Reference: "+code); go("Dashboard")
    else:
        st.markdown('<div class="kicker">PARTICIPANT WORKSPACE</div>',unsafe_allow_html=True)
        st.title(f'Welcome, {user["name"].split()[0]}.')
        papers=run("SELECT * FROM papers WHERE participant_id=? ORDER BY id DESC",(user["id"],))
        cols=st.columns(3)
        with cols[0]: metric("TOTAL SUBMISSIONS",len(papers),"Your research papers")
        with cols[1]: metric("VERIFIED",sum(p["verification"]=="Verified" for p in papers),"Available for review")
        with cols[2]: metric("PUBLISHED",sum(p["published"] for p in papers),"Final decisions")
        if st.button("＋ Submit a paper"): go("Submit a paper")
        st.subheader("My submissions")
        if not papers: st.info("No submissions yet. Start by submitting your research paper.")
        for p in papers:
            with st.container(border=True):
                st.markdown("**"+p["title"]+"**"); st.caption(f'{p["code"]} · {p["subject"]} · {p["created"]}')
                a,b=st.columns(2)
                with a: badge(p["verification"])
                with b: badge(p["result"] if p["published"] else "Pending")
                with st.expander("View details"): paper_info(getpaper(p["id"]))

# Admin pages
elif user["role"]=="admin":
    if st.session_state.page=="Manage judges":
        st.markdown('<div class="kicker">REVIEW TEAM</div>',unsafe_allow_html=True); st.title("Manage judges")
        with st.form("newjudge"):
            name=st.text_input("Judge name"); email=st.text_input("Judge email"); pw=st.text_input("Temporary password",type="password")
            ok=st.form_submit_button("Create judge account")
        if ok:
            if not name.strip() or not email.strip() or len(pw)<8: st.error("Enter name, email and password of at least 8 characters.")
            elif run("SELECT id FROM users WHERE email=?",(email.strip(),),True): st.error("Email already exists.")
            else:
                write("INSERT INTO users(name,email,password,role,created) VALUES(?,?,?,?,?)",(name.strip(),email.strip().lower(),hashpw(pw),"judge",stamp()))
                st.success("Judge account created.")
        st.subheader("Registered judges")
        for j in run("SELECT name,email FROM users WHERE role='judge' ORDER BY name"):
            with st.container(border=True): st.write("**"+j["name"]+"**"); st.caption(j["email"])
    else:
        st.markdown('<div class="kicker">ADMINISTRATION / CONTROL CENTRE</div>',unsafe_allow_html=True)
        st.title("Conference overview.")
        papers=run("SELECT p.*,u.name participant_name,u.email participant_email FROM papers p JOIN users u ON u.id=p.participant_id ORDER BY p.id DESC")
        cols=st.columns(4)
        with cols[0]: metric("TOTAL PAPERS",len(papers),"All submissions")
        with cols[1]: metric("PENDING",sum(p["verification"]=="Pending" for p in papers),"Awaiting verification")
        with cols[2]: metric("VERIFIED",sum(p["verification"]=="Verified" for p in papers),"Ready for review")
        with cols[3]: metric("PUBLISHED",sum(p["published"] for p in papers),"Final decisions")
        st.subheader("Paper management")
        if not papers: st.info("Participant submissions will appear here.")
        for p in papers:
            av,n=score(p["id"])
            with st.container(border=True):
                st.markdown("**"+p["title"]+"**")
                st.caption(f'{p["code"]} · {p["subject"]} · {p["participant_name"]} ({p["participant_email"]})')
                st.caption(f'Verification: {p["verification"]} · Reviews: {n} · Average: {av if av is not None else "—"}')
                with st.expander("Open submission and manage"):
                    paper_info(getpaper(p["id"]),True)
                    if not p["published"]:
                        with st.form(f'verify{p["id"]}'):
                            action=st.selectbox("Verification decision",["Verified","Rejected"],index=0 if p["verification"]=="Verified" else 1)
                            note=st.text_input("Admin note",value=p["admin_note"] or "")
                            ok=st.form_submit_button("Save verification")
                        if ok:
                            write("UPDATE papers SET verification=?,admin_note=? WHERE id=? AND published=0",(action,note,p["id"]))
                            st.success("Verification updated."); st.rerun()
                        if p["verification"]=="Verified":
                            if n==0: st.warning("At least one judge review is required before publishing.")
                            else:
                                with st.form(f'publish{p["id"]}'):
                                    result=st.selectbox("Final decision",["Selected","Average","Rejected"])
                                    pub=st.form_submit_button("Publish result")
                                if pub:
                                    write("UPDATE papers SET result=?,published=1 WHERE id=?",(result,p["id"]))
                                    st.success("Result published."); st.rerun()
        if st.button("Manage judge accounts →"): go("Manage judges")

# Judge pages
elif user["role"]=="judge":
    st.markdown('<div class="kicker">JUDGE WORKSPACE</div>',unsafe_allow_html=True)
    st.title("Review desk.")
    papers=run("SELECT p.*,u.name participant_name FROM papers p JOIN users u ON u.id=p.participant_id WHERE p.verification='Verified' AND p.published=0 ORDER BY p.id DESC")
    reviewed={r["paper_id"] for r in run("SELECT paper_id FROM reviews WHERE judge_id=?",(user["id"],))}
    cols=st.columns(2)
    with cols[0]: metric("AVAILABLE PAPERS",len(papers),"Verified submissions")
    with cols[1]: metric("YOUR REVIEWS",len(reviewed),"Evaluations submitted")
    st.subheader("Review queue")
    if not papers: st.success("No verified papers are waiting for review.")
    for p in papers:
        with st.container(border=True):
            st.markdown("**"+p["title"]+"**"); st.caption(f'{p["code"]} · {p["subject"]} · {p["participant_name"]}')
            badge("Reviewed" if p["id"] in reviewed else "Pending")
            with st.expander("Read paper and evaluate"):
                paper_info(getpaper(p["id"]))
                old=run("SELECT * FROM reviews WHERE paper_id=? AND judge_id=?",(p["id"],user["id"]),True)
                with st.form(f'review{p["id"]}'):
                    mark=st.number_input("Score (0–100)",0,100,int(old["score"]) if old else 70)
                    feedback=st.text_area("Feedback",value=old["feedback"] if old else "",height=130)
                    ok=st.form_submit_button("Save evaluation")
                if ok:
                    if len(feedback.strip())<10: st.error("Feedback must be at least 10 characters.")
                    elif old:
                        write("UPDATE reviews SET score=?,feedback=?,updated=? WHERE id=?",(int(mark),feedback.strip(),stamp(),old["id"]))
                        st.success("Evaluation updated."); st.rerun()
                    else:
                        write("INSERT INTO reviews(paper_id,judge_id,score,feedback,created,updated) VALUES(?,?,?,?,?,?)",
                              (p["id"],user["id"],int(mark),feedback.strip(),stamp(),stamp()))
                        st.success("Evaluation saved."); st.rerun()

st.divider()
st.caption("CONFERRA · CONFERENCE MANAGEMENT SYSTEM · OOSE MINI PROJECT")
