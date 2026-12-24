from flask import Flask, request, redirect, session, g
import sqlite3, os, shutil, datetime
app = Flask(__name__)
app.secret_key = "chattonmagick123"
os.makedirs("static/uploads", exist_ok=True)
os.makedirs("static/avatars", exist_ok=True)
os.makedirs("backups", exist_ok=True)

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(os.path.join(os.path.dirname(os.path.abspath(__file__)), "chattonmagick.db")); g.db.execute("PRAGMA journal_mode=WAL"); g.db.execute("PRAGMA synchronous=FULL"); g.db.execute("PRAGMA foreign_keys=ON"); g.db.execute("PRAGMA busy_timeout=5000")
        g.db.row_factory = sqlite3.Row
    return g.db

def init():
    try:
        _db=os.path.join(os.path.dirname(os.path.abspath(__file__)),"chattonmagick.db")
        if os.path.exists(_db): shutil.copy2(_db, os.path.join("backups","chattonmagick_"+datetime.datetime.now().strftime("%Y%m%d_%H%M%S")+".db"))
    except: pass
    d=db()
    d.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, username TEXT UNIQUE, password TEXT, bio TEXT DEFAULT '', pic TEXT DEFAULT '')")
    try: d.execute("ALTER TABLE users ADD COLUMN pic TEXT DEFAULT ''")
    except: pass
    d.execute("CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY, user_id INTEGER, caption TEXT, image TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, sender_id INTEGER, receiver_id INTEGER, text TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS likes(id INTEGER PRIMARY KEY, post_id INTEGER, user_id INTEGER, UNIQUE(post_id,user_id))")
    d.execute("CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY, post_id INTEGER, user_id INTEGER, text TEXT)")
    d.commit()
with app.app_context(): init()

def avatar(pic, size=40):
    if pic:
        return f"<img src='/static/uploads/{pic}' style='width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;vertical-align:middle'>"
    else:
        return f"<span style='display:inline-block;width:{size}px;height:{size}px;border-radius:50%;background:#1877F2;color:#fff;text-align:center;line-height:{size}px;font-weight:bold;vertical-align:middle'>?</span>"

def BASE(title, body, show_nav=False):
    nav = "" if not show_nav else "<div class='nav'><a href='/home'>🏠<br>Home</a><a href='/friends'>👥<br>Friends</a><a href='/camera' class='big'>+</a><a href='/inbox'>💬<br>Chats</a><a href='/profile'>👤<br>Profile</a></div>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><link rel='manifest' href='/static/manifest.json'><meta name='theme-color' content='#1877F2'><link rel='apple-touch-icon' href='/static/icon-192.png'><title>{title} | ChattonMagick</title><style>body{{background:#f0f2f5;color:#050505;font-family:sans-serif;margin:0;padding:10px;padding-bottom:80px}}input,textarea{{width:100%;padding:12px;margin:6px 0;border-radius:10px;border:1px solid #ccc;font-size:16px;box-sizing:border-box}}button{{background:#1877F2;color:#fff;padding:12px 15px;border:none;border-radius:10px;font-weight:bold;width:100%;font-size:16px}}img.post{{width:100%;border-radius:12px}}.card{{background:#fff;padding:12px;border-radius:12px;margin-bottom:12px}}.nav{{position:fixed;bottom:0;left:0;right:0;background:#fff;display:flex;justify-content:space-around;padding:10px 0;border-top:1px solid #ddd}}.nav a{{color:#050505;text-decoration:none;text-align:center;font-size:12px}}.nav a.big{{background:#1877F2;color:#fff;font-size:22px;padding:5px 18px;border-radius:16px;margin-top:-22px}}.like-btn{{background:#e4e6eb;color:#050505;width:auto;padding:8px 15px}}.liked{{background:#1877F2;color:#fff;width:auto;padding:8px 15px}}.comment{{background:#f0f2f5;padding:8px;border-radius:10px;margin:5px 0}}</style></head><body><style>body.dark{{background:#121212 !important;color:#fff !important;}}body.dark .card{{background:#1e1e1e !important;color:#fff !important;}}</style><script>if(localStorage.getItem('theme')=='dark'){{document.body.classList.add('dark');}}</script><h2 style='color:#1877F2'>{title}</h2>{body}{nav}<script>if('serviceWorker' in navigator){{navigator.serviceWorker.register('/static/sw.js')}}</script></body></html>"

@app.teardown_appcontext
def close(e):
    d=g.pop('db',None)
    if d: d.close()

@app.route('/')
def index():
    if 'user' in session: return redirect('/home')
    return BASE('ChattonMagick', "<div style='text-align:center;padding-top:60px'><h1 style='color:#1877F2;font-size:44px'>ChattonMagick</h1><p>Connect and chat with friends.</p><br><a href='/register'><button>Create Account</button></a><br><br><a href='/login'><button style='background:#42b883'>Log In</button></a></div>", show_nav=False)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        try:
            db().execute("INSERT INTO users(name,username,password) VALUES(?,?,?)",(request.form['name'],request.form['username'],request.form['password'])); db().commit(); return redirect('/login')
        except: return BASE('Create Account', "<p>Username taken!</p><a href='/register'><button>Try Again</button></a>", show_nav=False)
    return BASE('Create Account', "<form method='post'><input name='name' placeholder='Full Name' required><input name='username' placeholder='Username' required><input name='password' type='password' placeholder='Password' required><button>Create Account</button></form><br><a href='/login'>Already have account? Log In</a>", show_nav=False)

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute("SELECT * FROM users WHERE username=? AND password=?",(request.form['username'],request.form['password'])).fetchone()
        if u:
            session['user']=u['id']; return redirect('/home')
        return BASE('Log In', "<p>Wrong login!</p><a href='/login'><button>Try Again</button></a>", show_nav=False)
    return BASE('Log In', "<form method='post'><input name='username' placeholder='Username' required><input name='password' type='password' placeholder='Password' required><button>Log In</button></form><br><a href='/register'>No account? Create One</a>", show_nav=False)

@app.route('/logout')
def logout():
    session.clear(); return redirect('/')

@app.route('/like/<int:post_id>')
def like(post_id):
    if 'user' not in session: return redirect('/')
    try: db().execute("INSERT INTO likes(post_id,user_id) VALUES(?,?)",(post_id,session['user']))
    except: db().execute("DELETE FROM likes WHERE post_id=? AND user_id=?",(post_id,session['user']))
    db().commit(); return redirect('/home')

@app.route('/comment/<int:post_id>', methods=['POST'])
def comment(post_id):
    if 'user' not in session: return redirect('/')
    db().execute("INSERT INTO comments(post_id,user_id,text) VALUES(?,?,?)",(post_id,session['user'],request.form['text'])); db().commit(); return redirect('/home')

@app.route('/delete/<int:post_id>')
def delete_post(post_id):
    if 'user' not in session: return redirect('/')
    p=db().execute("SELECT * FROM posts WHERE id=?",(post_id,)).fetchone()
    if p and p['user_id']==session['user']:
        db().execute("DELETE FROM likes WHERE post_id=?",(post_id,))
        db().execute("DELETE FROM comments WHERE post_id=?",(post_id,))
        db().execute("DELETE FROM posts WHERE id=?",(post_id,))
        db().commit()
    return redirect('/home')

@app.route('/home')
def home():
    if 'user' not in session: return redirect('/')
    posts=db().execute("SELECT posts.*, users.username, users.name, users.pic, users.is_verified FROM posts JOIN users ON posts.user_id=users.id ORDER BY posts.id DESC").fetchall()
    html=""
    seen = set()
    story_users = []
    for p in posts:
        if p['username'] not in seen:
            seen.add(p['username'])
            story_users.append(p)
    stories_html = "<div style='display:flex;gap:14px;overflow-x:auto;padding:10px 8px;border-bottom:1px solid #eee'>" + ''.join(f"<a href='/user/{u['username']}' style='text-align:center;text-decoration:none;color:#000;flex:0 0 auto'><div style='border:3px solid #e1306c;border-radius:50%;padding:2px'>{avatar(u['pic'], 60)}</div><div style='font-size:12px;margin-top:4px;max-width:64px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'>{u['username']}</div></a>" for u in story_users) + "</div>"
    for p in posts:
        likes=db().execute("SELECT COUNT(*) as c FROM likes WHERE post_id=?",(p['id'],)).fetchone()['c']
        liked=db().execute("SELECT * FROM likes WHERE post_id=? AND user_id=?",(p['id'],session['user'])).fetchone()
        comments=db().execute("SELECT comments.*, users.username, users.pic, users.is_verified FROM comments JOIN users ON comments.user_id=users.id WHERE post_id=? ORDER BY comments.id",(p['id'],)).fetchall()
        delete_btn = f" <a href='/delete/{p['id']}' onclick=\"return confirm('Delete this post?')\"><button style='background:#e41e3f;width:auto;padding:8px 15px'>🗑️ Delete</button></a>" if p['user_id']==session['user'] else ""
        html+=f"<div class='card'>{avatar(p['pic'],40)} <b>{p['name']} @{p['username']}{' <span style="display:inline-block;background:#FFC107;color:#000;border-radius:50%;width:16px;height:16px;line-height:16px;text-align:center;font-size:11px;font-weight:bold;vertical-align:middle">✓</span>' if p['is_verified'] else ''}</b><p>{p['caption'] or ''}</p>{'<img class=post src=/static/uploads/'+p['image']+'>' if p['image'] else ''}<br><br><a href='/like/{p['id']}'><button class='{'liked' if liked else 'like-btn'}'>👍 Like ({likes})</button></a><a href='/user/{p['username']}' style='float:right;text-decoration:none'><button style='background:#222;color:#fff;border:1px solid #444;padding:6px 10px;border-radius:20px'>👤 View Creator</button></a>{delete_btn}<hr>"
        for c in comments:
            html+=f"<div class='comment'>{avatar(c['pic'],25)} <b>@{c['username']}{' <span style="display:inline-block;background:#FFC107;color:#000;border-radius:50%;width:16px;height:16px;line-height:16px;text-align:center;font-size:11px;font-weight:bold;vertical-align:middle">✓</span>' if c['is_verified'] else ''}:</b> {c['text']}</div>"
        html+=f"<form method='post' action='/comment/{p['id']}' style='display:flex;gap:5px'><input name='text' placeholder='Write a comment...' required style='flex:1'><button style='width:80px'>Post</button></form></div>"
    if not posts: html="<p>No posts yet. Tap + to post!</p>"
    html = stories_html + html
    return BASE('🏠 Home', html, show_nav=True)

@app.route('/post', methods=['GET','POST'])
def post():
    if 'user' not in session: return redirect('/')
    if request.method=='POST':
        f=request.files.get('image'); fn=""
        if f and f.filename:
            fn=f.filename; f.save(os.path.join("static/uploads",fn))
        db().execute("INSERT INTO posts(user_id,caption,image) VALUES(?,?,?)",(session['user'],request.form.get('caption',''),fn)); db().commit(); return redirect('/home')
    return BASE('New Post', "<form method='post' enctype='multipart/form-data'><textarea name='caption' placeholder='What is on your mind?'></textarea><input type='file' name='image'><button>Post</button></form>", show_nav=True)

@app.route('/friends')
def friends():
    if 'user' not in session: return redirect('/')
    users=db().execute("SELECT * FROM users WHERE id!=?",(session['user'],)).fetchall()
    html="".join([f"<div class='card' style='display:flex;justify-content:space-between;align-items:center'><span>{avatar(u['pic'],40)} <b>{u['name']} @{u['username']}</b></span> <a href='/chat/{u['id']}'>Message</a></div>" for u in users]) or "<p>No other users yet.</p>"
    return BASE('👥 Friends', html, show_nav=True)

@app.route('/inbox')
def inbox():
    if 'user' not in session: return redirect('/')
    users=db().execute("SELECT DISTINCT users.* FROM messages JOIN users ON users.id=messages.receiver_id WHERE messages.sender_id=? UNION SELECT DISTINCT users.* FROM messages JOIN users ON users.id=messages.sender_id WHERE messages.receiver_id=?",(session['user'],session['user'])).fetchall()
    html="".join([f"<a href='/chat/{u['id']}' style='color:#050505;text-decoration:none'><div class='card'>{avatar(u['pic'],40)} {u['name']} @{u['username']}</div></a>" for u in users]) or "<p>No chats yet. Go to Friends and message someone.</p>"
    return BASE('💬 Chats', html, show_nav=True)

@app.route('/chat/<int:uid>', methods=['GET','POST'])
def chat(uid):
    if 'user' not in session: return redirect('/')
    if request.method=='POST':
        db().execute("INSERT INTO messages(sender_id,receiver_id,text) VALUES(?,?,?)",(session['user'],uid,request.form['text'])); db().commit()
    u=db().execute("SELECT * FROM users WHERE id=?",(uid,)).fetchone()
    msgs=db().execute("SELECT * FROM messages WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?) ORDER BY id",(session['user'],uid,uid,session['user'])).fetchall()
    html="".join([f"<div style='text-align:{'right' if m['sender_id']==session['user'] else 'left'};margin:5px'><span style='background:{'#1877F2;color:#fff' if m['sender_id']==session['user'] else '#e4e6eb'};padding:8px 12px;border-radius:16px;display:inline-block'>{m['text']}</span></div>" for m in msgs])
    return BASE(f"{avatar(u['pic'],35)} Chat {u['name']}", html+"<form method='post' style='position:fixed;bottom:70px;left:10px;right:10px;display:flex;gap:5px'><input name='text' placeholder='Aa...' required style='flex:1'><button style='width:80px'>Send</button></form>", show_nav=True)

@app.route('/profile', methods=['GET','POST'])
def profile():
    if 'user' not in session: return redirect('/')
    u=db().execute("SELECT * FROM users WHERE id=?",(session['user'],)).fetchone()
    if not u:
        session.clear()
        return redirect("/login")
    if request.method=='POST':
        f=request.files.get('pic'); pic=u['pic'] or ''
        if f and f.filename:
            pic=f.filename; f.save(os.path.join("static/uploads",pic))
        db().execute("UPDATE users SET bio=?, pic=? WHERE id=?",(request.form['bio'],pic,session['user'])); db().commit(); return redirect('/profile')
    posts=db().execute("SELECT * FROM posts WHERE user_id=? ORDER BY id DESC",(session['user'],)).fetchall()
    badge=' <span style="display:inline-block;background:#FFD700;color:#000;border-radius:50%;width:16px;height:16px;line-height:16px;text-align:center;font-size:11px;font-weight:bold;vertical-align:middle">✓</span>' if u['is_verified']==1 else ''
    html=f"<div class='card' style='text-align:center'>{avatar(u['pic'],120)}<h3>{u['name']} @{u['username']}</h3><p>{u['bio'] or 'No bio yet'}</p><form method='post' enctype='multipart/form-data'><label><b>Change Profile Picture:</b></label><input type='file' name='pic'><textarea name='bio' placeholder='Bio...'>{u['bio'] or ''}</textarea><button>Save Profile</button></form></div><br><a href='/settings'><button style='background:#2d88ff'>⚙️ Settings</button></a> <a href='/logout'><button style='background:#e41e3f'>Log Out</button></a><h3>Your Posts</h3>" + "".join([f"<div class='card'><p>{p['caption'] or ''}</p>{'<img class=post src=/static/uploads/'+p['image']+'>' if p['image'] else ''}<br><br><a href='/delete/{p['id']}' onclick=\"return confirm('Delete this post?')\"><button style='background:#e41e3f;width:auto;padding:8px 15px'>🗑️ Delete</button></a></div>" for p in posts])
    return BASE('👤 Profile', html, show_nav=True)


@app.route('/settings')
def settings():
    if 'user' not in session: return redirect('/')
    html = """<div class='card'><h3>Settings</h3><button id='themeToggle' style='width:100%;margin:10px 0;'>Switch to Dark Mode</button><br><a href='/verify'><button style='width:100%;margin:10px 0;background:#0a84ff;'>Verify Me</button></a><br><a href='/profile'><button>Back to Profile</button></a></div><script>const b=document.getElementById('themeToggle');function t(){if(localStorage.getItem('theme')=='dark'){document.body.classList.add('dark');b.innerText='Switch to Bright Mode';}else{document.body.classList.remove('dark');b.innerText='Switch to Dark Mode';}}b.onclick=function(){localStorage.setItem('theme',localStorage.getItem('theme')=='dark'?'light':'dark');t();};t();</script>"""
    try:
        pending=db.execute("SELECT COUNT(*) FROM verify_requests WHERE status='pending'").fetchone()[0]
    except:
        pending=0
    _o=db().execute("SELECT username FROM users WHERE id=?", (session['user'],)).fetchone()
    if _o and _o[0].strip()=='realyungalhaji':
        html+=f"<div class='card'><h3>Owner Panel</h3><p>{pending} pending verification request(s)</p><a href='/admin/verifications'><button style='width:100%;background:#1877F2'>Verification Requests ({pending})</button></a></div>"
    return BASE('⚙️ Settings', html, show_nav=True)


# --- VERIFY SYSTEM START ---
def ensure_verify():
    d=db()
    d.execute("CREATE TABLE IF NOT EXISTS verify_requests (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, full_name TEXT, username TEXT, region TEXT, city TEXT, phone TEXT, reason TEXT, status TEXT DEFAULT 'pending', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    cols=[r[1] for r in d.execute("PRAGMA table_info(users)").fetchall()]
    if 'is_verified' not in cols:
        d.execute("ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 0")
    d.commit()

@app.route('/verify', methods=['GET','POST'])
def verify():
    if 'user' not in session: return redirect('/')
    ensure_verify()
    u=db().execute("SELECT * FROM users WHERE id=?", (session['user'],)).fetchone()
    if u and u['is_verified']==1:
        return BASE('Verify Me', "<div class='card' style='text-align:center'><h3>You are already Verified ✅</h3><br><a href='/profile'><button>Back to Profile</button></a></div>", show_nav=True)
    req=db().execute("SELECT * FROM verify_requests WHERE user_id=? AND status='pending'", (session['user'],)).fetchone()
    if req:
        return BASE('Verify Me', "<div class='card' style='text-align:center'><h3>Request Pending ⏳</h3><p>Your verification request is waiting for approval by the owner.</p><br><a href='/profile'><button>Back to Profile</button></a></div>", show_nav=True)
    if request.method=='POST':
        db().execute("INSERT INTO verify_requests (user_id,full_name,username,region,city,phone,reason) VALUES (?,?,?,?,?,?,?)", (session['user'], request.form.get('full_name',''), request.form.get('username',''), request.form.get('region',''), request.form.get('city',''), request.form.get('phone',''), request.form.get('reason','')))
        db.execute("INSERT INTO notifications (user_id,message) VALUES (?,?)", (1, 'New verification request from @'+request.form.get('username','')))
        db().commit()
        return BASE('Verify Me', "<div class='card' style='text-align:center'><h3>Submitted Successfully ✅</h3><p>Waiting for approval by YuNg Alhaji.</p><br><a href='/profile'><button>Back to Profile</button></a></div>", show_nav=True)
    html=f"""<div class='card'><h3>Verify Me</h3><p>Fill your correct details. Owner will review.</p><form method='post' onsubmit="document.getElementById('phone_full').value=document.getElementById('pcode').value+document.getElementById('pnum').value"><label style='display:block;margin-top:10px'>Full Name</label><input name='full_name' required placeholder='Your full name' style='width:100%;display:block'><label style='display:block;margin-top:10px'>Username</label><input name='username' value="{u['username']}" readonly style='width:100%;display:block'><label style='display:block;margin-top:10px'>Country</label><select id='country' name='country' required onchange='loadStates()' style='width:100%;display:block;padding:10px;border:1px solid #ccc;border-radius:8px'><option value=''>Loading Countries...</option></select><label style='display:block;margin-top:10px'>Region / State</label><select id='region' name='region' required onchange='loadCities()' style='width:100%;display:block;padding:10px;border:1px solid #ccc;border-radius:8px'><option value=''>Select State</option></select><label style='display:block;margin-top:10px'>City / Area</label><select id='city' name='city' required style='width:100%;display:block;padding:10px;border:1px solid #ccc;border-radius:8px'><option value=''>Select City</option></select><label style='display:block;margin-top:10px'>Phone Number</label><div style='display:flex;gap:5px'><select id='pcode' style='width:35%;padding:10px;border:1px solid #ccc;border-radius:8px'><option>+234</option></select><input id='pnum' required placeholder='8012345678' style='width:65%'></div><input type='hidden' id='phone_full' name='phone'><label style='display:block;margin-top:10px'>Reason for Verification</label><textarea name='reason' required placeholder='Why do you want verification?' style='width:100%;display:block'></textarea><br><button style='width:100%;background:#1877F2'>Submit Request</button></form><br><a href='/profile'><button style='width:100%'>Back</button></a></div><script>var codes={{}};async function loadAll(){{try{{let r=await fetch('https://countriesnow.space/api/v0.1/countries/codes');let j=await r.json();let c=document.getElementById('country');let p=document.getElementById('pcode');c.innerHTML="<option value=''>Select Country</option>";p.innerHTML="";j.data.forEach(function(x){{c.innerHTML+="<option>"+x.name+"</option>";codes[x.name]=x.dial_code;p.innerHTML+="<option>"+x.dial_code+"</option>"}});c.value='Nigeria';p.value='+234';loadStates()}}catch(e){{alert('Check internet and refresh')}}}}async function loadStates(){{var co=document.getElementById('country').value;var s=document.getElementById('region');var ct=document.getElementById('city');s.innerHTML="<option value=''>Loading States...</option>";ct.innerHTML="<option value=''>Select City</option>";if(codes[co])document.getElementById('pcode').value=codes[co];if(!co)return;try{{let r=await fetch('https://countriesnow.space/api/v0.1/countries/states/q?country='+encodeURIComponent(co));let j=await r.json();s.innerHTML="<option value=''>Select State</option>";if(j.data&&j.data.states){{j.data.states.forEach(function(x){{s.innerHTML+="<option>"+x.name+"</option>"}})}}}}catch(e){{s.innerHTML="<option value=''>Select State</option>"}}}}async function loadCities(){{var co=document.getElementById('country').value;var st=document.getElementById('region').value;var ct=document.getElementById('city');ct.innerHTML="<option value=''>Loading Cities...</option>";if(!co||!st)return;try{{let r=await fetch('https://countriesnow.space/api/v0.1/countries/state/cities/q?country='+encodeURIComponent(co)+'&state='+encodeURIComponent(st));let j=await r.json();ct.innerHTML="<option value=''>Select City</option>";if(j.data){{j.data.forEach(function(x){{ct.innerHTML+="<option>"+x+"</option>"}})}}}}catch(e){{ct.innerHTML="<option value=''>Select City</option>"}}}}loadAll();</script>"""
    return BASE('Verify Me', html, show_nav=True)

@app.route('/admin/verifications')
def admin_verifications():
    if 'user' not in session: return redirect('/')
    _db=db(); _o=_db.execute("SELECT username FROM users WHERE id=?", (session['user'],)).fetchone()
    if not _o or _o[0]!='realyungalhaji': return redirect('/')
    ensure_verify()
    u=db().execute("SELECT * FROM users WHERE id=?", (session['user'],)).fetchone()
    if not u or u['username']!='realyungalhaji':
        return BASE('Access Denied', "<div class='card'><h3>Access Denied ❌</h3><p>Only owner YuNg Alhaji can view this page.</p></div>", show_nav=True)
    reqs=db().execute("SELECT * FROM verify_requests WHERE status='pending' ORDER BY id DESC").fetchall()
    html="<div class='card'><h3>Verification Requests (Owner Only)</h3></div>"
    if not reqs: html+="<div class='card'><p>No pending requests.</p></div>"
    for r in reqs:
        html+=f"<div class='card'><p><b>Full Name:</b> {r['full_name']}<br><b>Username:</b> @{r['username']}<br><b>Region:</b> {r['region']}<br><b>City:</b> {r['city']}<br><b>Phone:</b> {r['phone']}<br><b>Reason:</b> {r['reason']}</p><form method='post' action='/admin/verify-action' style='display:inline'><input type='hidden' name='id' value='{r['id']}'><input type='hidden' name='action' value='approve'><button style='background:#42b883'>Approve ✅</button></form> <form method='post' action='/admin/verify-action' style='display:inline'><input type='hidden' name='id' value='{r['id']}'><input type='hidden' name='action' value='reject'><button style='background:#e41e3f'>Reject ❌</button></form></div>"
    html+="<div class='card'><a href='/profile'><button style='width:100%'>Back to Profile</button></a></div>"
    return BASE('Admin Verifications', html, show_nav=True)

@app.route('/admin/verify-action', methods=['POST'])
def admin_verify_action():
    if 'user' not in session: return redirect('/')
    ensure_verify()
    u=db().execute("SELECT * FROM users WHERE id=?", (session['user'],)).fetchone()
    if not u or u['username']!='realyungalhaji': return redirect('/home')
    rid=request.form.get('id'); act=request.form.get('action')
    r=db().execute("SELECT * FROM verify_requests WHERE id=?", (rid,)).fetchone()
    if r:
        if act=='approve':
            db().execute("UPDATE verify_requests SET status='approved' WHERE id=?", (rid,))
            db().execute("UPDATE users SET is_verified=1 WHERE id=?", (r['user_id'],))
        else:
            db().execute("UPDATE verify_requests SET status='rejected' WHERE id=?", (rid,))
        db().commit()
    return redirect('/admin/verifications')
# --- VERIFY SYSTEM END ---

# --- FRIEND PROFILE PAGE ---
@app.route('/user/<username>')
def user_profile(username):
    if 'user' not in session:
        return redirect('/')
    u = db().execute("SELECT * FROM users WHERE LOWER(TRIM(username))=LOWER(TRIM(?))", (username,)).fetchone()
    if not u:
        return 'User not found', 404
    badge = '<span style="display:inline-block;background:#FFD700;color:#000;border-radius:50%;width:16px;height:16px;line-height:16px;text-align:center;font-size:11px;font-weight:bold;vertical-align:middle">\u2713</span>' if u['is_verified']==1 else ''
    posts = db().execute("SELECT * FROM posts WHERE user_id=? ORDER BY id DESC", (u['id'],)).fetchall()
    posts_html = "<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:8px'>" + ''.join(f"<div class='card' style='padding:0;overflow:hidden'><p style='padding:8px'>{p['caption']}</p>" + (f"<img class='post' style='width:100%;aspect-ratio:1/1;object-fit:cover;display:block' src='/static/uploads/{p['image']}'>" if p['image'] else '') + "</div>" for p in posts) + "</div>" or "<p style='color:#888;text-align:center'>No posts yet.</p>"
    bio = u['bio'] or ''
    return '<div style="background:#000;color:#fff;min-height:100vh;padding:16px;font-family:sans-serif"><a href="/home" style="color:#fff">Back</a><div style="text-align:center">' + avatar(u['pic'],80) + '<h2>' + u['name'] + ' ' + badge + '</h2><p style="color:#888">@' + u['username'] + '</p><p style="color:#ccc">' + bio + '</p></div><h3>Posts</h3>' + posts_html + '</div>'
# --- END ---

import time as _time, base64 as _b64, os as _os
@app.route('/camera', methods=['GET','POST'])
def camera_upload():
    u = session.get('username') or session.get('user') or 'user'
    pic = ''
    try:
        for _u in USERS:
            if isinstance(_u, dict) and _u.get('username') == u:
                pic = _u.get('pic','') or _u.get('avatar','')
        if not pic and isinstance(USERS, dict) and u in USERS:
            pic = USERS[u].get('pic','') if isinstance(USERS[u], dict) else ''
    except Exception:
        pass
    if request.method == 'POST':
        caption = request.form.get('caption','') or request.form.get('text','') or ''
        post_to = request.form.getlist('post_to') or ['feed']
        img_path = ''
        f = request.files.get('image') or request.files.get('file') or request.files.get('photo')
        data = request.form.get('image_data','')
        _os.makedirs('static/uploads', exist_ok=True)
        fname = f"static/uploads/{int(_time.time())}_{u}.jpg"
        if f and getattr(f, 'filename', ''):
            f.save(fname); img_path = '/' + fname
        elif data and ',' in data:
            try:
                open(fname,'wb').write(_b64.b64decode(data.split(',',1)[1])); img_path = '/' + fname
            except Exception:
                pass
        now = int(_time.time())
        if 'story' in post_to:
            STORIES.append({'username': u, 'pic': pic, 'caption': caption, 'image': img_path, 'created': now, 'expires': now + 24*3600})
        if 'feed' in post_to:
            try:
                posts.append({'username': u, 'pic': pic, 'caption': caption, 'text': caption, 'image': img_path, 'img': img_path, 'likes': 0, 'time': now})
            except Exception:
                pass
        return redirect('/')
    html = """
<style>
*{box-sizing:border-box}html,body{margin:0!important;padding:0!important;background:#000!important;width:100%!important}
body > div, body > main, body > section{max-width:none!important;width:100%!important;margin:0!important;padding:0!important}
</style>
<div style='position:fixed!important;inset:0!important;top:0!important;left:0!important;width:100vw!important;height:100dvh!important;height:100vh!important;max-width:none!important;margin:0!important;display:flex;flex-direction:column;background:#000;overflow:hidden;z-index:9999;font-family:Arial;color:#fff'>
<div style='flex:1;position:relative;min-height:0;background:#000;width:100%'>
<video id='cam' autoplay playsinline muted style='width:100%;height:100%;object-fit:cover;display:block'></video>
<canvas id='cv' style='display:none'></canvas>
<img id='preview' style='position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:none;z-index:2'>
<div id='textModeBox' style='position:absolute;inset:0;display:none;align-items:center;justify-content:center;z-index:2;background:rgba(0,0,0,.35);padding:20px'><textarea id='textInput' placeholder='Type something...' style='width:100%;background:transparent;border:none;outline:none;color:#fff;font-size:28px;font-weight:bold;text-align:center;resize:none'></textarea></div>
<div style='position:absolute;top:0;left:0;right:0;display:flex;justify-content:space-between;align-items:center;padding:calc(10px + env(safe-area-inset-top)) 14px 10px;z-index:5'>
<button type='button' onclick="window.location.href='/'" style='background:rgba(0,0,0,.45);border:none;color:#fff;font-size:26px;width:40px;height:40px;border-radius:50%'>&times;</button>
<button type='button' onclick="document.getElementById('soundInput').click()" style='background:rgba(0,0,0,.55);color:#fff;border:none;border-radius:20px;padding:9px 15px;font-size:14px;max-width:55vw;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>&#9835; <span id='soundLabel'>Add sound</span></button>
<button type='button' id='topSwitch' style='background:rgba(0,0,0,.45);border:none;color:#fff;font-size:22px;width:40px;height:40px;border-radius:50%'>&#8635;</button>
</div>
<div style='position:absolute;right:10px;top:72px;display:flex;flex-direction:column;gap:14px;z-index:5;text-align:center;font-size:11px'>
<button type='button' id='flashBtn' style='background:rgba(0,0,0,.35);border:none;color:#fff;font-size:22px;border-radius:12px;padding:6px'>&#9889;<div>Flash</div></button>
<button type='button' id='timerBtn' style='background:rgba(0,0,0,.35);border:none;color:#fff;font-size:22px;border-radius:12px;padding:6px'>&#9201;<div id='timerLabel'>Timer</div></button>
<button type='button' id='effectBtn' style='background:rgba(0,0,0,.35);border:none;color:#fff;font-size:22px;border-radius:12px;padding:6px'>&#9634;<div>Effects</div></button>
<button type='button' id='sideSwitch' style='background:rgba(0,0,0,.35);border:none;color:#fff;font-size:22px;border-radius:12px;padding:6px'>&#8646;<div>Flip</div></button>
</div>
</div>
<div style='background:#000;padding:6px 12px calc(48px + env(safe-area-inset-bottom));flex:0 0 auto;width:100%'>
<div style='display:flex;justify-content:center;gap:clamp(10px,4vw,18px);font-size:14px;padding:2px 0;flex-wrap:nowrap'>
<button type='button' class='modeBtn' data-mode='10m' style='background:none;border:none;color:#bbb;padding:5px 6px'>10m</button>
<button type='button' class='modeBtn' data-mode='60s' style='background:none;border:none;color:#bbb;padding:5px 6px'>60s</button>
<button type='button' class='modeBtn' data-mode='15s' style='background:none;border:none;color:#bbb;padding:5px 6px'>15s</button>
<button type='button' class='modeBtn active' data-mode='PHOTO' style='background:#fff;color:#000;border:none;border-radius:16px;padding:5px 12px;font-weight:bold'>PHOTO</button>
<button type='button' class='modeBtn' data-mode='TEXT' style='background:none;border:none;color:#bbb;padding:5px 6px'>TEXT</button>
</div>
<div style='display:flex;align-items:center;justify-content:space-between;padding:6px 0;gap:8px'>
<button type='button' onclick="document.getElementById('gal').click()" style='width:64px;height:46px;border-radius:22px;background:#222;color:#fff;border:1px solid #555;font-size:12px;flex:0 0 auto'>Gallery</button>
<button type='button' id='capBtn' style='width:72px;height:72px;flex:0 0 72px;border-radius:50%;border:4px solid #fff;background:#fff;color:#000;font-size:11px;font-weight:bold'>CAPTURE</button>
<button type='button' onclick="document.getElementById('gal').click()" style='width:64px;height:46px;border-radius:22px;background:#222;color:#fff;border:1px solid #555;font-size:12px;flex:0 0 auto'>Gallery</button>
</div>
<div style='display:flex;justify-content:space-between;align-items:center;border-top:1px solid #222;padding-top:8px;font-size:13px'>
<button type='button' onclick="document.getElementById('gal').click()" style='background:none;border:none;color:#fff;font-size:20px'>&#128247;</button>
<button type='button' onclick="alert('LIVE coming soon - use CAMERA for now')" style='background:none;border:none;color:#888'>LIVE</button>
<button type='button' style='background:none;border:none;color:#fff;font-weight:bold'>CAMERA</button>
<button type='button' onclick="window.location.href='/post'" style='background:none;border:none;color:#888'>CREATE</button>
</div>
<div style='display:flex;justify-content:space-between;align-items:center;background:#000;border-top:1px solid #333;margin:10px -12px -12px;padding:10px 6px calc(40px + env(safe-area-inset-bottom))'>
<a href='/' style='flex:1;text-align:center;color:#fff;text-decoration:none;font-size:12px'>&#127968;<br>Home</a>
<a href='/friends' style='flex:1;text-align:center;color:#bbb;text-decoration:none;font-size:12px'>&#128101;<br>Friends</a>
<a href='/camera' style='flex:1;text-align:center;color:#fff;text-decoration:none;font-size:12px'><span style='display:inline-block;width:44px;height:44px;line-height:40px;border-radius:50%;background:#fff;color:#000;font-size:22px;font-weight:bold;border:3px solid #e1306c'>+</span><br>Upload</a>
<a href='/inbox' style='flex:1;text-align:center;color:#bbb;text-decoration:none;font-size:12px'>&#9993;<br>Inbox</a>
<a href='/profile' style='flex:1;text-align:center;color:#bbb;text-decoration:none;font-size:12px'>&#128100;<br>Profile</a>
</div>
</div>
<div id='postPanel' style='display:none;position:absolute;inset:auto 0 0 0;background:#fff;color:#000;padding:14px;padding-bottom:calc(56px + env(safe-area-inset-bottom));z-index:10;border-radius:16px 16px 0 0;max-height:85dvh;overflow:auto'>
<form method='POST' enctype='multipart/form-data'>
<input type='file' id='gal' name='image' accept='image/*' style='display:none'>
<input type='file' id='soundInput' name='sound' accept='audio/*' style='display:none'>
<input type='hidden' name='image_data' id='image_data'>
<input type='hidden' name='caption' id='hiddenCaption'>
<textarea id='captionBox' placeholder='Add caption...' style='width:100%;padding:10px;border-radius:8px;border:1px solid #ddd;font-size:15px'></textarea>
<div style='display:flex;gap:10px;margin:10px 0'>
<button type='submit' name='post_to' value='story' style='flex:1;padding:14px 8px;background:#1877f2;color:#fff;border:none;border-radius:10px;font-weight:900;font-size:15px'>Post to Story</button>
<button type='submit' name='post_to' value='feed' style='flex:1;padding:14px 8px;background:#000;color:#fff;border:none;border-radius:10px;font-weight:900;font-size:15px'>Post to Feed</button>
</div>
<p style='text-align:center;color:#666;font-size:12px;margin:0 0 8px'>Story disappears completely after 24 hours. Feed is a public post on Home + Profile.</p>
<button type='button' onclick="document.getElementById('postPanel').style.display='none';document.getElementById('preview').style.display='none'" style='width:100%;padding:10px;margin-top:8px;background:#eee;border:none;border-radius:8px'>Retake</button>
</form>
<p id='camMsg' style='text-align:center;color:#666;font-size:12px'>Allow camera permission. If camera does not open, use Gallery.</p>
</div>
</div>
<script>
let facing='user', stream=null, flashOn=false, timerSec=0, effectIdx=0, currentMode='PHOTO';
let filters=['none','grayscale(1)','sepia(.7)','contrast(1.3) saturate(1.4)','brightness(1.2) hue-rotate(40deg)'];
async function startCam(){
  try{
    if(stream) stream.getTracks().forEach(t=>t.stop());
    stream = await navigator.mediaDevices.getUserMedia({video:{facingMode:facing}, audio:false});
    document.getElementById('cam').srcObject = stream;
    document.getElementById('cam').style.filter = filters[effectIdx];
  }catch(e){ document.getElementById('camMsg').innerText='Camera not available. Use Gallery.'; }
}
startCam();
function flip(){ facing = facing==='user' ? 'environment' : 'user'; startCam(); }
document.getElementById('topSwitch').onclick=flip; document.getElementById('sideSwitch').onclick=flip;
document.getElementById('flashBtn').onclick=async()=>{
  try{
    let track = stream.getVideoTracks()[0];
    flashOn=!flashOn;
    await track.applyConstraints({advanced:[{torch:flashOn}]});
  }catch(e){ alert('Flash not supported on this phone, using bright effect instead'); document.getElementById('cam').style.filter = flashOn ? 'brightness(1.6)' : filters[effectIdx]; }
};
document.getElementById('timerBtn').onclick=()=>{
  timerSec = timerSec===0 ? 3 : timerSec===3 ? 10 : 0;
  document.getElementById('timerLabel').innerText = timerSec===0 ? 'Timer' : timerSec+'s';
};
document.getElementById('effectBtn').onclick=()=>{
  effectIdx=(effectIdx+1)%filters.length;
  document.getElementById('cam').style.filter=filters[effectIdx];
  document.getElementById('preview').style.filter=filters[effectIdx];
};
document.getElementById('soundInput').onchange=(e)=>{
  let f=e.target.files[0]; if(f) document.getElementById('soundLabel').innerText=f.name.slice(0,14);
};
document.querySelectorAll('.modeBtn').forEach(b=>{
  b.onclick=()=>{
    document.querySelectorAll('.modeBtn').forEach(x=>{x.style.background='none';x.style.color='#bbb';x.style.fontWeight='normal'});
    b.style.background='#fff'; b.style.color='#000'; b.style.fontWeight='bold'; b.style.borderRadius='16px'; b.style.padding='5px 12px';
    currentMode=b.dataset.mode;
    document.getElementById('textModeBox').style.display = currentMode==='TEXT' ? 'flex' : 'none';
    document.getElementById('capBtn').innerText = currentMode==='TEXT' ? 'ADD TEXT' : 'CAPTURE';
  };
});
function showPost(){
  document.getElementById('postPanel').style.display='block';
  document.getElementById('hiddenCaption').value = document.getElementById('captionBox').value + (currentMode==='TEXT' ? ' ' + document.getElementById('textInput').value : '');
}
document.getElementById('capBtn').onclick=()=>{
  let doCap=()=>{
    if(currentMode==='TEXT'){ document.getElementById('image_data').value=''; showPost(); return; }
    let v=document.getElementById('cam'); let c=document.getElementById('cv'); c.width=v.videoWidth||720; c.height=v.videoHeight||960;
    c.getContext('2d').filter=filters[effectIdx]; c.getContext('2d').drawImage(v,0,0,c.width,c.height);
    let d=c.toDataURL('image/jpeg',0.85);
    document.getElementById('image_data').value=d;
    let p=document.getElementById('preview'); p.src=d; p.style.display='block';
    showPost();
  };
  if(timerSec===0) doCap(); else setTimeout(doCap, timerSec*1000);
};
document.getElementById('captionBox').oninput=(e)=>{ document.getElementById('hiddenCaption').value=e.target.value; };
document.getElementById('gal').onchange=(e)=>{
  let f=e.target.files[0]; if(!f) return;
  let r=new FileReader(); r.onload=()=>{ let p=document.getElementById('preview'); p.src=r.result; p.style.display='block'; document.getElementById('image_data').value=r.result; showPost(); };
  r.readAsDataURL(f);
};
</script>
"""
    return BASE(' New Post', html, show_nav=True) if 'BASE' in globals() else html


# --- NOTIFICATIONS - ADDITIVE ONLY ---
def init_notifications():
    d = db()
    d.execute('CREATE TABLE IF NOT EXISTS notifications (id INTEGER PRIMARY KEY, username TEXT, sender TEXT, text TEXT, link TEXT, is_read INTEGER DEFAULT 0)')
    d.commit()

with app.app_context():
    init_notifications()

def add_notification(username, sender, text, link):
    try:
        d = db()
        d.execute('INSERT INTO notifications (username, sender, text, link) VALUES (?,?,?,?)', (username, sender, text, link))
        d.commit()
    except:
        pass

@app.route('/notifications')
def notifications_page():
    if 'user' not in session:
        return redirect('/login')
    me = session['user']
    d = db()
    notes = d.execute('SELECT * FROM notifications WHERE username=? ORDER BY id DESC LIMIT 50', (me,)).fetchall()
    d.execute('UPDATE notifications SET is_read=1 WHERE username=?', (me,))
    d.commit()
    html = f'<h2>Notifications for {me}</h2><a href="/chat">Back to Chat</a> | <a href="/home">Home</a><hr>'
    if not notes:
        html += '<p>No notifications yet. Your old chat still works.</p>'
    for n in notes:
        html += f'<p><a href="{n["link"]}"><b>{n["sender"]}:</b> {n["text"]}</a></p>'
    return html

# --- MEDIA CHAT - ADDITIVE ONLY, DOES NOT TOUCH OLD CODE ---
import os
from werkzeug.utils import secure_filename
UPLOAD_FOLDER2 = 'uploads'
os.makedirs(UPLOAD_FOLDER2, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER2

def init_media_chat():
    d = db()
    d.execute('CREATE TABLE IF NOT EXISTS chat_media (id INTEGER PRIMARY KEY, sender TEXT, receiver TEXT, type TEXT, filename TEXT, text TEXT)')
    d.commit()

with app.app_context():
    init_media_chat()

@app.route('/media_files/<filename>')
def media_files(filename):
    from flask import send_from_directory
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/media_chat', methods=['GET','POST'])
def media_chat():
    if 'user' not in session:
        return redirect('/login')
    me = session['user']
    d = db()
    if request.method == 'POST':
        text = request.form.get('text','')
        ftype = 'text'
        fname = ''
        if 'file' in request.files:
            f = request.files['file']
            if f.filename != '':
                fname = secure_filename(f.filename)
                f.save(os.path.join(app.config['UPLOAD_FOLDER'], fname))
                if fname.lower().endswith(('.png','.jpg','.jpeg','.gif','.webp')):
                    ftype = 'photo'
                elif fname.lower().endswith(('.mp4','.mov','.webm','.3gp')):
                    ftype = 'video'
                elif fname.lower().endswith(('.mp3','.wav','.ogg','.webm','.m4a')):
                    ftype = 'voice'
                else:
                    ftype = 'photo'
        d.execute('INSERT INTO chat_media (sender, receiver, type, filename, text) VALUES (?,?,?,?,?)', (me, 'all', ftype, fname, text))
        d.commit()
    msgs = d.execute('SELECT * FROM chat_media ORDER BY id DESC LIMIT 50').fetchall()
    html = f'<h2>ChattonMagick - Pictures, Videos & Voice</h2><p>Hi {me}</p><a href="/chat">Back to Chat</a> | <a href="/notifications">Notifications</a><hr>'
    html += '''<form method="post" enctype="multipart/form-data">
    Message: <input name="text" placeholder="Type a message"><br><br>
    Picture / Video / Voice file: <input type="file" name="file" accept="image/*,video/*,audio/*"><br><br>
    <button>Send</button></form><hr>
    <h3>Record Voice Message</h3>
    <button type="button" onclick="startRec()">Start Recording</button>
    <button type="button" onclick="stopRec()">Stop & Send</button>
    <p id="recStatus">Not recording</p>
    <script>
    let rec, chunks=[];
    async function startRec(){
      let stream = await navigator.mediaDevices.getUserMedia({audio:true});
      rec = new MediaRecorder(stream); chunks=[];
      rec.ondataavailable = e => chunks.push(e.data);
      rec.onstop = async () => {
        let blob = new Blob(chunks, {type:'audio/webm'});
        let fd = new FormData(); fd.append('file', blob, 'voice.webm'); fd.append('text','Voice message');
        await fetch('/media_chat', {method:'POST', body:fd});
        location.reload();
      };
      rec.start(); document.getElementById('recStatus').innerText='Recording... tap Stop & Send';
    }
    function stopRec(){ if(rec) rec.stop(); }
    </script><hr>
    '''
    for m in msgs:
        html += f'<p><b>{m["sender"]}:</b> {m["text"]}<br>'
        if m["type"] == 'photo' and m["filename"]:
            html += f'<img src="/media_files/{m["filename"]}" width="250">'
        if m["type"] == 'video' and m["filename"]:
            html += f'<video src="/media_files/{m["filename"]}" width="250" controls></video>'
        if m["type"] == 'voice' and m["filename"]:
            html += f'<audio src="/media_files/{m["filename"]}" controls></audio>'
        html += '</p><hr>'
    return html

# --- MEDIA BUTTONS ON EVERY CHAT PAGE - ADDITIVE ONLY ---
MEDIA_BAR = '''
<div id="waBar" style="position:fixed;bottom:110px;left:8px;right:8px;display:flex;align-items:center;gap:6px;z-index:9999;">
<div style="flex:1;display:flex;align-items:center;background:#202c33;border-radius:30px;padding:8px 10px;gap:8px;">
<span style="font-size:22px;">😊</span>
<input id="waInput" placeholder="Message" style="flex:1;background:transparent;border:none;outline:none;color:white;font-size:16px;" oninput="waCheck()">
<span onclick="document.getElementById('waFile').click()" style="font-size:22px;cursor:pointer;">📎</span>
<span onclick="document.getElementById('waCam').click()" style="font-size:22px;cursor:pointer;">📷</span>
</div>
<button id="waSendBtn" onclick="waSend()" style="width:48px;height:48px;min-width:48px;border-radius:50%;border:none;background:#00a884;color:white;font-size:22px;">🎤</button>
</div>
<form id="waForm" method="post" action="/media_chat" enctype="multipart/form-data" style="display:none;">
<input type="file" id="waFile" name="file" accept="image/*,video/*,audio/*" onchange="document.getElementById('waForm').submit()">
<input type="file" id="waCam" name="file" accept="image/*,video/*" capture="environment" onchange="document.getElementById('waForm').submit()">
<input type="hidden" name="text" id="waTextHidden" value="">
</form>
<p id="voiceStatus" style="position:fixed;bottom:170px;left:0;right:0;text-align:center;z-index:9999;background:yellow;display:none;">Recording... tap green button again to stop & send</p>
<script>
let vRec, vChunks=[];
function waCheck(){
  let v = document.getElementById('waInput').value.trim();
  document.getElementById('waSendBtn').innerText = v ? '➤' : '🎤';
}
async function waSend(){
  let inp = document.getElementById('waInput');
  let v = inp.value.trim();
  if(v){
    let fd = new FormData(); fd.append('text', v);
    await fetch('/media_chat',{method:'POST',body:fd});
    inp.value=''; waCheck(); location.reload(); return;
  }
  if(vRec && vRec.state=='recording'){ vRec.stop(); return; }
  let s = await navigator.mediaDevices.getUserMedia({audio:true});
  vRec = new MediaRecorder(s); vChunks=[];
  vRec.ondataavailable = e => vChunks.push(e.data);
  vRec.onstop = async () => {
    let b = new Blob(vChunks,{type:'audio/webm'});
    let fd = new FormData(); fd.append('file', b, 'voice.webm'); fd.append('text','Voice message');
    await fetch('/media_chat',{method:'POST',body:fd});
    document.getElementById('voiceStatus').style.display='none';
    location.reload();
  };
  vRec.start();
  document.getElementById('voiceStatus').style.display='block';
}
</script>
'''

@app.after_request
def add_media_buttons_to_chat(response):
    try:
        if response.content_type and 'text/html' in response.content_type:
            path = request.path
            if path.startswith('/chat') or path.startswith('/chats'):
                data = response.get_data(as_text=True)
                if 'mediaBar' not in data and '</body>' in data:
                    data = data.replace('</body>', MEDIA_BAR + '</body>')
                    response.set_data(data)
    except Exception:
        pass
    return response
if __name__=='__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
