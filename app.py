from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3, datetime, random

app = Flask(__name__)
app.secret_key = 'lms_secret_key_2024_xyz'
DATABASE = 'lms.db'

# ─── DB ────────────────────────────────────────────────────────────────────────

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'student',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, description TEXT, category TEXT,
            duration INTEGER, level TEXT DEFAULT 'Débutant',
            instructor_id INTEGER, created_at TEXT, status TEXT DEFAULT 'published',
            FOREIGN KEY (instructor_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER, title TEXT NOT NULL, content_type TEXT DEFAULT 'text',
            content TEXT, order_num INTEGER, duration INTEGER,
            FOREIGN KEY (course_id) REFERENCES courses(id)
        );
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, course_id INTEGER, enrolled_at TEXT,
            progress INTEGER DEFAULT 0, completed_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (course_id) REFERENCES courses(id)
        );
        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER, title TEXT NOT NULL, description TEXT,
            FOREIGN KEY (course_id) REFERENCES courses(id)
        );
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id INTEGER, text TEXT NOT NULL, type TEXT DEFAULT 'multiple',
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        );
        CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER, text TEXT NOT NULL, is_correct INTEGER DEFAULT 0,
            FOREIGN KEY (question_id) REFERENCES questions(id)
        );
        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, quiz_id INTEGER, score REAL, completed_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        );
    ''')

    if not conn.execute('SELECT id FROM users WHERE email = "admin@lms.com"').fetchone():
        now = datetime.datetime.now().isoformat()
        # Admin
        conn.execute('INSERT INTO users (username,email,password_hash,role,created_at) VALUES (?,?,?,?,?)',
            ('Administrateur','admin@lms.com',generate_password_hash('admin123'),'admin',now))
        # Instructor
        conn.execute('INSERT INTO users (username,email,password_hash,role,created_at) VALUES (?,?,?,?,?)',
            ('Prof. Martin','martin@lms.com',generate_password_hash('martin123'),'instructor',now))
        # Students
        for name, email in [('Alice Dupont','alice@lms.com'),('Bob Martin','bob@lms.com'),
                             ('Claire Bernard','claire@lms.com'),('David Petit','david@lms.com'),
                             ('Emma Rousseau','emma@lms.com'),('François Leroy','francois@lms.com')]:
            conn.execute('INSERT INTO users (username,email,password_hash,role,created_at) VALUES (?,?,?,?,?)',
                (name, email, generate_password_hash('student123'), 'student', now))
        conn.commit()

        instr = conn.execute('SELECT id FROM users WHERE email="martin@lms.com"').fetchone()['id']
        courses_data = [
            ('Python pour Débutants','Maîtrisez les fondamentaux de Python : variables, boucles, fonctions et POO.','Programmation',20,'Débutant'),
            ('Développement Web avec Flask','Créez des applications web modernes avec Flask, SQLite et Jinja2.','Programmation',30,'Intermédiaire'),
            ('Machine Learning Fondamentaux','Initiez-vous au ML avec NumPy, Pandas et scikit-learn.','Data Science',40,'Avancé'),
            ('SQL & Bases de Données','Maîtrisez les requêtes SQL, la modélisation et les transactions.','Data',15,'Débutant'),
            ('Design UX/UI','Principes du design centré utilisateur, wireframes et prototypes.','Design',25,'Intermédiaire'),
            ('Docker & DevOps','Conteneurisez vos applications et automatisez vos déploiements.','DevOps',35,'Avancé'),
        ]
        course_ids = []
        for title, desc, cat, dur, lvl in courses_data:
            cur = conn.execute('INSERT INTO courses (title,description,category,duration,level,instructor_id,created_at,status) VALUES (?,?,?,?,?,?,?,?)',
                (title, desc, cat, dur, lvl, instr, now, 'published'))
            course_ids.append(cur.lastrowid)

        lessons_per_course = {
            course_ids[0]: [('Introduction à Python','Bienvenue ! Python est un langage polyvalent...',1,30),
                            ('Variables et Types','int, float, str, list, dict...',2,45),
                            ('Structures de contrôle','if, for, while, try/except...',3,60),
                            ('Fonctions et modules','def, lambda, import...',4,50)],
            course_ids[1]: [('Introduction à Flask','Flask est un micro-framework WSGI...',1,30),
                            ('Routes et Templates','@app.route, Jinja2...',2,45),
                            ('Formulaires et SQLite','WTForms, SQLite...',3,60)],
            course_ids[2]: [('NumPy & Pandas','Arrays, DataFrames...',1,45),
                            ('Régression Linéaire','sklearn, fit, predict...',2,60)],
        }
        for cid, lsns in lessons_per_course.items():
            for title, content, order, dur in lsns:
                conn.execute('INSERT INTO lessons (course_id,title,content_type,content,order_num,duration) VALUES (?,?,?,?,?,?)',
                    (cid, title, 'text', content, order, dur))

        students = conn.execute('SELECT id FROM users WHERE role="student"').fetchall()
        for student in students:
            enrolled = random.sample(course_ids, random.randint(2, 4))
            for cid in enrolled:
                prog = random.randint(0, 100)
                done = now if prog == 100 else None
                conn.execute('INSERT INTO enrollments (user_id,course_id,enrolled_at,progress,completed_at) VALUES (?,?,?,?,?)',
                    (student['id'], cid, now, prog, done))

        # Quiz
        cur = conn.execute('INSERT INTO quizzes (course_id,title,description) VALUES (?,?,?)',
            (course_ids[0], 'Quiz Python — Bases', 'Testez vos connaissances sur les fondamentaux'))
        qz_id = cur.lastrowid

        quiz_content = [
            ('Quel symbole est utilisé pour les commentaires en Python ?', [('#',1),('//',0),('/*',0),('--',0)]),
            ('Comment créer une liste en Python ?', [('[1,2,3]',1),('(1,2,3)',0),('{1,2,3}',0),('<1,2,3>',0)]),
            ('Quel mot-clé définit une fonction ?', [('def',1),('func',0),('function',0),('define',0)]),
            ('Comment afficher du texte en Python ?', [('print("texte")',1),('echo "texte"',0),('console.log("texte")',0),('puts "texte"',0)]),
        ]
        for q_text, answers in quiz_content:
            cur = conn.execute('INSERT INTO questions (quiz_id,text,type) VALUES (?,?,?)', (qz_id, q_text, 'multiple'))
            q_id = cur.lastrowid
            for a_text, is_correct in answers:
                conn.execute('INSERT INTO answers (question_id,text,is_correct) VALUES (?,?,?)', (q_id, a_text, is_correct))

        # Some quiz attempts
        for student in students[:4]:
            score = random.uniform(40, 100)
            conn.execute('INSERT INTO quiz_attempts (user_id,quiz_id,score,completed_at) VALUES (?,?,?,?)',
                (student['id'], qz_id, score, now))

        conn.commit()
    conn.close()

# ─── AUTH ───────────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    return redirect(url_for('dashboard') if 'user_id' in session else url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            session.update({'user_id': user['id'], 'username': user['username'],
                           'role': user['role'], 'email': user['email']})
            flash(f'Bienvenue, {user["username"]} !', 'success')
            return redirect(url_for('dashboard'))
        flash('Email ou mot de passe incorrect', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ─── DASHBOARD ─────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    stats = {
        'courses':     db.execute('SELECT COUNT(*) FROM courses').fetchone()[0],
        'students':    db.execute('SELECT COUNT(*) FROM users WHERE role="student"').fetchone()[0],
        'enrollments': db.execute('SELECT COUNT(*) FROM enrollments').fetchone()[0],
        'completed':   db.execute('SELECT COUNT(*) FROM enrollments WHERE completed_at IS NOT NULL').fetchone()[0],
    }
    recent_courses = db.execute('''
        SELECT c.*, u.username as instructor_name, COUNT(e.id) as enrolled
        FROM courses c LEFT JOIN users u ON c.instructor_id=u.id
        LEFT JOIN enrollments e ON c.id=e.course_id
        GROUP BY c.id ORDER BY c.created_at DESC LIMIT 4
    ''').fetchall()
    recent_students = db.execute('''
        SELECT u.*, COUNT(e.id) as enrolled, AVG(e.progress) as avg_prog
        FROM users u LEFT JOIN enrollments e ON u.id=e.user_id
        WHERE u.role="student" GROUP BY u.id ORDER BY u.created_at DESC LIMIT 5
    ''').fetchall()
    course_stats = db.execute('''
        SELECT c.title, c.category, COUNT(e.id) as total,
               COALESCE(AVG(e.progress),0) as avg_prog
        FROM courses c LEFT JOIN enrollments e ON c.id=e.course_id
        GROUP BY c.id ORDER BY total DESC
    ''').fetchall()
    return render_template('dashboard.html', stats=stats, recent_courses=recent_courses,
                           recent_students=recent_students, course_stats=course_stats)

# ─── COURSES ───────────────────────────────────────────────────────────────────

@app.route('/courses')
@login_required
def courses():
    db = get_db()
    cat = request.args.get('category', '')
    search = request.args.get('search', '')
    q = '''SELECT c.*, u.username as instructor_name,
                  COUNT(DISTINCT e.id) as enrolled, COUNT(DISTINCT l.id) as lessons
           FROM courses c
           LEFT JOIN users u ON c.instructor_id=u.id
           LEFT JOIN enrollments e ON c.id=e.course_id
           LEFT JOIN lessons l ON c.id=l.course_id'''
    params, conds = [], []
    if cat:   conds.append('c.category=?');            params.append(cat)
    if search: conds.append('(c.title LIKE ? OR c.description LIKE ?)'); params += [f'%{search}%']*2
    if conds: q += ' WHERE ' + ' AND '.join(conds)
    q += ' GROUP BY c.id ORDER BY c.created_at DESC'
    courses_list = db.execute(q, params).fetchall()
    categories = [r[0] for r in db.execute('SELECT DISTINCT category FROM courses WHERE category IS NOT NULL').fetchall()]
    return render_template('courses.html', courses=courses_list, categories=categories,
                           current_category=cat, search=search)

@app.route('/courses/new', methods=['GET', 'POST'])
@login_required
def new_course():
    if request.method == 'POST':
        db = get_db()
        db.execute('INSERT INTO courses (title,description,category,duration,level,instructor_id,created_at,status) VALUES (?,?,?,?,?,?,?,?)',
            (request.form['title'], request.form['description'], request.form['category'],
             request.form['duration'], request.form['level'], session['user_id'],
             datetime.datetime.now().isoformat(), 'published'))
        db.commit()
        flash('Cours créé avec succès !', 'success')
        return redirect(url_for('courses'))
    return render_template('course_form.html', course=None, action='Créer')

@app.route('/courses/<int:cid>')
@login_required
def course_detail(cid):
    db = get_db()
    course = db.execute('SELECT c.*, u.username as instructor_name FROM courses c LEFT JOIN users u ON c.instructor_id=u.id WHERE c.id=?', (cid,)).fetchone()
    if not course:
        flash('Cours introuvable', 'error'); return redirect(url_for('courses'))
    lessons = db.execute('SELECT * FROM lessons WHERE course_id=? ORDER BY order_num', (cid,)).fetchall()
    enrollments = db.execute('SELECT e.*, u.username, u.email FROM enrollments e JOIN users u ON e.user_id=u.id WHERE e.course_id=? ORDER BY e.enrolled_at DESC', (cid,)).fetchall()
    quizzes = db.execute('SELECT q.*, COUNT(qs.id) as q_count FROM quizzes q LEFT JOIN questions qs ON q.id=qs.quiz_id WHERE q.course_id=? GROUP BY q.id', (cid,)).fetchall()
    return render_template('course_detail.html', course=course, lessons=lessons, enrollments=enrollments, quizzes=quizzes)

@app.route('/courses/<int:cid>/edit', methods=['GET', 'POST'])
@login_required
def edit_course(cid):
    db = get_db()
    course = db.execute('SELECT * FROM courses WHERE id=?', (cid,)).fetchone()
    if not course: flash('Cours introuvable', 'error'); return redirect(url_for('courses'))
    if request.method == 'POST':
        db.execute('UPDATE courses SET title=?,description=?,category=?,duration=?,level=? WHERE id=?',
            (request.form['title'], request.form['description'], request.form['category'],
             request.form['duration'], request.form['level'], cid))
        db.commit(); flash('Cours modifié !', 'success')
        return redirect(url_for('course_detail', cid=cid))
    return render_template('course_form.html', course=course, action='Modifier')

@app.route('/courses/<int:cid>/delete', methods=['POST'])
@login_required
def delete_course(cid):
    db = get_db()
    for tbl in ['lessons', 'enrollments', 'quizzes']:
        db.execute(f'DELETE FROM {tbl} WHERE course_id=?', (cid,))
    db.execute('DELETE FROM courses WHERE id=?', (cid,))
    db.commit(); flash('Cours supprimé', 'success')
    return redirect(url_for('courses'))

@app.route('/courses/<int:cid>/lessons/add', methods=['POST'])
@login_required
def add_lesson(cid):
    db = get_db()
    max_ord = db.execute('SELECT MAX(order_num) FROM lessons WHERE course_id=?', (cid,)).fetchone()[0] or 0
    db.execute('INSERT INTO lessons (course_id,title,content_type,content,order_num,duration) VALUES (?,?,?,?,?,?)',
        (cid, request.form['title'], request.form['content_type'],
         request.form['content'], max_ord + 1, request.form.get('duration', 30)))
    db.commit(); flash('Leçon ajoutée !', 'success')
    return redirect(url_for('course_detail', cid=cid))

@app.route('/lessons/<int:lid>/delete', methods=['POST'])
@login_required
def delete_lesson(lid):
    db = get_db()
    lesson = db.execute('SELECT course_id FROM lessons WHERE id=?', (lid,)).fetchone()
    db.execute('DELETE FROM lessons WHERE id=?', (lid,))
    db.commit(); flash('Leçon supprimée', 'success')
    return redirect(url_for('course_detail', cid=lesson['course_id']))

# ─── STUDENTS ──────────────────────────────────────────────────────────────────

@app.route('/students')
@login_required
def students():
    db = get_db()
    search = request.args.get('search', '')
    q = '''SELECT u.*, COUNT(DISTINCT e.id) as enrolled,
                  COUNT(DISTINCT CASE WHEN e.completed_at IS NOT NULL THEN e.id END) as completed,
                  COALESCE(AVG(e.progress),0) as avg_prog
           FROM users u LEFT JOIN enrollments e ON u.id=e.user_id
           WHERE u.role="student"'''
    params = []
    if search: q += ' AND (u.username LIKE ? OR u.email LIKE ?)'; params += [f'%{search}%']*2
    q += ' GROUP BY u.id ORDER BY u.created_at DESC'
    return render_template('students.html', students=db.execute(q, params).fetchall(), search=search)

@app.route('/students/add', methods=['POST'])
@login_required
def add_student():
    db = get_db()
    email = request.form['email']
    if db.execute('SELECT id FROM users WHERE email=?', (email,)).fetchone():
        flash('Cet email est déjà utilisé', 'error'); return redirect(url_for('students'))
    db.execute('INSERT INTO users (username,email,password_hash,role,created_at) VALUES (?,?,?,?,?)',
        (request.form['username'], email, generate_password_hash(request.form['password']),
         'student', datetime.datetime.now().isoformat()))
    db.commit(); flash(f'Apprenant ajouté !', 'success')
    return redirect(url_for('students'))

@app.route('/students/<int:sid>')
@login_required
def student_detail(sid):
    db = get_db()
    student = db.execute('SELECT * FROM users WHERE id=?', (sid,)).fetchone()
    if not student: flash('Apprenant introuvable', 'error'); return redirect(url_for('students'))
    enrollments = db.execute('SELECT e.*, c.title as course_title, c.category FROM enrollments e JOIN courses c ON e.course_id=c.id WHERE e.user_id=? ORDER BY e.enrolled_at DESC', (sid,)).fetchall()
    attempts = db.execute('SELECT qa.*, q.title as quiz_title, c.title as course_title FROM quiz_attempts qa JOIN quizzes q ON qa.quiz_id=q.id JOIN courses c ON q.course_id=c.id WHERE qa.user_id=? ORDER BY qa.completed_at DESC', (sid,)).fetchall()
    available = db.execute('SELECT * FROM courses WHERE id NOT IN (SELECT course_id FROM enrollments WHERE user_id=?)', (sid,)).fetchall()
    return render_template('student_detail.html', student=student, enrollments=enrollments, attempts=attempts, available_courses=available)

@app.route('/students/<int:sid>/enroll', methods=['POST'])
@login_required
def enroll_student(sid):
    db = get_db()
    cid = request.form['course_id']
    if db.execute('SELECT id FROM enrollments WHERE user_id=? AND course_id=?', (sid, cid)).fetchone():
        flash('Déjà inscrit', 'error'); return redirect(url_for('student_detail', sid=sid))
    db.execute('INSERT INTO enrollments (user_id,course_id,enrolled_at,progress) VALUES (?,?,?,0)',
        (sid, cid, datetime.datetime.now().isoformat()))
    db.commit(); flash('Inscription réussie !', 'success')
    return redirect(url_for('student_detail', sid=sid))

@app.route('/enrollments/<int:eid>/progress', methods=['POST'])
@login_required
def update_progress(eid):
    db = get_db()
    prog = int(request.form.get('progress', 0))
    done = datetime.datetime.now().isoformat() if prog == 100 else None
    db.execute('UPDATE enrollments SET progress=?, completed_at=? WHERE id=?', (prog, done, eid))
    db.commit()
    return jsonify({'success': True, 'progress': prog})

@app.route('/students/<int:sid>/delete', methods=['POST'])
@login_required
def delete_student(sid):
    db = get_db()
    db.execute('DELETE FROM enrollments WHERE user_id=?', (sid,))
    db.execute('DELETE FROM quiz_attempts WHERE user_id=?', (sid,))
    db.execute('DELETE FROM users WHERE id=?', (sid,))
    db.commit(); flash('Apprenant supprimé', 'success')
    return redirect(url_for('students'))

# ─── QUIZZES ───────────────────────────────────────────────────────────────────

@app.route('/quizzes')
@login_required
def quizzes():
    db = get_db()
    qs = db.execute('''SELECT q.*, c.title as course_title,
                              COUNT(DISTINCT qs.id) as q_count,
                              COUNT(DISTINCT qa.id) as attempts,
                              COALESCE(AVG(qa.score),0) as avg_score
                       FROM quizzes q JOIN courses c ON q.course_id=c.id
                       LEFT JOIN questions qs ON q.id=qs.quiz_id
                       LEFT JOIN quiz_attempts qa ON q.id=qa.quiz_id
                       GROUP BY q.id ORDER BY q.id DESC''').fetchall()
    courses_list = db.execute('SELECT id, title FROM courses ORDER BY title').fetchall()
    return render_template('quizzes.html', quizzes=qs, courses=courses_list)

@app.route('/quizzes/new', methods=['POST'])
@login_required
def new_quiz():
    db = get_db()
    db.execute('INSERT INTO quizzes (course_id,title,description) VALUES (?,?,?)',
        (request.form['course_id'], request.form['title'], request.form['description']))
    db.commit(); flash('Quiz créé !', 'success')
    return redirect(url_for('quizzes'))

@app.route('/quizzes/<int:qid>')
@login_required
def quiz_detail(qid):
    db = get_db()
    quiz = db.execute('SELECT q.*, c.title as course_title FROM quizzes q JOIN courses c ON q.course_id=c.id WHERE q.id=?', (qid,)).fetchone()
    if not quiz: flash('Quiz introuvable', 'error'); return redirect(url_for('quizzes'))
    questions_raw = db.execute('SELECT * FROM questions WHERE quiz_id=?', (qid,)).fetchall()
    questions = [{'q': q, 'answers': db.execute('SELECT * FROM answers WHERE question_id=?', (q['id'],)).fetchall()} for q in questions_raw]
    attempts = db.execute('SELECT qa.*, u.username FROM quiz_attempts qa JOIN users u ON qa.user_id=u.id WHERE qa.quiz_id=? ORDER BY qa.completed_at DESC', (qid,)).fetchall()
    return render_template('quiz_detail.html', quiz=quiz, questions=questions, attempts=attempts)

@app.route('/quizzes/<int:qid>/question/add', methods=['POST'])
@login_required
def add_question(qid):
    db = get_db()
    cur = db.execute('INSERT INTO questions (quiz_id,text,type) VALUES (?,?,?)', (qid, request.form['text'], 'multiple'))
    qid_q = cur.lastrowid
    answers = request.form.getlist('answers[]')
    correct = request.form.get('correct', '0')
    for i, txt in enumerate(answers):
        if txt.strip():
            db.execute('INSERT INTO answers (question_id,text,is_correct) VALUES (?,?,?)', (qid_q, txt, int(str(i) == correct)))
    db.commit(); flash('Question ajoutée !', 'success')
    return redirect(url_for('quiz_detail', qid=qid))

@app.route('/quizzes/<int:qid>/attempt', methods=['POST'])
@login_required
def take_quiz(qid):
    db = get_db()
    questions = db.execute('SELECT * FROM questions WHERE quiz_id=?', (qid,)).fetchall()
    if not questions: flash('Aucune question dans ce quiz', 'error'); return redirect(url_for('quiz_detail', qid=qid))
    correct = sum(1 for q in questions if (
        a := db.execute('SELECT is_correct FROM answers WHERE id=?', (request.form.get(f'q_{q["id"]}'),)).fetchone()
    ) and a['is_correct'])
    score = correct / len(questions) * 100
    db.execute('INSERT INTO quiz_attempts (user_id,quiz_id,score,completed_at) VALUES (?,?,?,?)',
        (session['user_id'], qid, score, datetime.datetime.now().isoformat()))
    db.commit()
    flash(f'Résultat : {score:.0f}% ({correct}/{len(questions)} bonnes réponses)', 'success' if score >= 50 else 'error')
    return redirect(url_for('quiz_detail', qid=qid))

@app.route('/quizzes/<int:qid>/delete', methods=['POST'])
@login_required
def delete_quiz(qid):
    db = get_db()
    for q in db.execute('SELECT id FROM questions WHERE quiz_id=?', (qid,)).fetchall():
        db.execute('DELETE FROM answers WHERE question_id=?', (q['id'],))
    db.execute('DELETE FROM questions WHERE quiz_id=?', (qid,))
    db.execute('DELETE FROM quiz_attempts WHERE quiz_id=?', (qid,))
    db.execute('DELETE FROM quizzes WHERE id=?', (qid,))
    db.commit(); flash('Quiz supprimé', 'success')
    return redirect(url_for('quizzes'))

# ─── API ───────────────────────────────────────────────────────────────────────

@app.route('/api/stats')
@login_required
def api_stats():
    db = get_db()
    return jsonify({
        'courses':     db.execute('SELECT COUNT(*) FROM courses').fetchone()[0],
        'students':    db.execute('SELECT COUNT(*) FROM users WHERE role="student"').fetchone()[0],
        'enrollments': db.execute('SELECT COUNT(*) FROM enrollments').fetchone()[0],
        'completed':   db.execute('SELECT COUNT(*) FROM enrollments WHERE completed_at IS NOT NULL').fetchone()[0],
    })

if __name__ == '__main__':
    import sys, socket, threading, time, os

    PORT = int(os.environ.get('PORT', 8080))

    # Detect local network IP
    def get_local_ip():
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(('8.8.8.8', 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return '127.0.0.1'

    init_db()

    local_ip = get_local_ip()
    mode = sys.argv[1] if len(sys.argv) > 1 else 'local'

    bar = "═" * 56
    print(f"\n{bar}")
    print("  🎓  EduPlatform — LMS")
    print(bar)
    print(f"  Local      : http://localhost:{PORT}")
    print(f"  Réseau LAN : http://{local_ip}:{PORT}")

    # ── MODE PUBLIC via pyngrok ─────────────────────────
    if mode == 'public':
        try:
            from pyngrok import ngrok

            print(f"  Tunnel     : connexion ngrok en cours…")

            def run_flask():
                try:
                    from waitress import serve
                    serve(app, host='0.0.0.0', port=PORT, threads=4)
                except ImportError:
                    app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False)

            t = threading.Thread(target=run_flask, daemon=True)
            t.start()
            time.sleep(1.5)

            tunnel = ngrok.connect(PORT, "http")
            public_url = tunnel.public_url

            print(bar)
            print(f"  Local      : http://localhost:{PORT}")
            print(f"  Réseau LAN : http://{local_ip}:{PORT}")
            print(f"  🌐 PUBLIC  : \033[1;96m{public_url}\033[0m")
            print(bar)
            print("  Admin  : admin@lms.com  /  admin123")
            print("  Prof   : martin@lms.com /  martin123")
            print("  Élève  : alice@lms.com  /  student123")
            print(bar)
            print("  ✅ Lien public partageable sur internet !")
            print("  Ctrl+C pour arrêter le serveur\n")

            try:
                t.join()
            except KeyboardInterrupt:
                ngrok.kill()
                print("\n  Serveur arrêté proprement.")

        except ImportError:
            print()
            print("  ⚠  pyngrok non installé !")
            print("     Lancez d abord : pip install pyngrok")
            print(bar)
        except Exception as e:
            print()
            print(f"  ⚠  Erreur tunnel : {e}")
            print(f"     En attendant -> http://localhost:{PORT}")
            print(bar)
            app.run(host='0.0.0.0', port=PORT, debug=False)

    # ── MODE LAN (réseau local) ─────────────────────────
    elif mode == 'lan':
        print(f"\n  ✅ Accessible sur votre réseau Wi-Fi/LAN :")
        print(f"     → http://{local_ip}:{PORT}")
        print(bar)
        print("  Admin  : admin@lms.com / admin123")
        print("  Élève  : alice@lms.com / student123")
        print(f"{bar}")
        print("  Ctrl+C pour arrêter\n")
        try:
            from waitress import serve
            serve(app, host='0.0.0.0', port=PORT, threads=4)
        except ImportError:
            app.run(host='0.0.0.0', port=PORT, debug=False)

    # ── MODE PAR DÉFAUT : URL publique automatique ─────
    else:
        try:
            from pyngrok import ngrok

            def run_flask():
                try:
                    from waitress import serve
                    serve(app, host='0.0.0.0', port=PORT, threads=4)
                except ImportError:
                    app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False)

            t = threading.Thread(target=run_flask, daemon=True)
            t.start()
            time.sleep(1.5)

            tunnel = ngrok.connect(PORT, "http")
            public_url = tunnel.public_url

            print(bar)
            print(f"  Local      : http://localhost:{PORT}")
            print(f"  Réseau LAN : http://{local_ip}:{PORT}")
            print(f"  🌐 PUBLIC  : \033[1;96m{public_url}\033[0m")
            print(bar)
            print("  Admin  : admin@lms.com  /  admin123")
            print("  Prof   : martin@lms.com /  martin123")
            print("  Élève  : alice@lms.com  /  student123")
            print(bar)
            print("  ✅ Copier le lien PUBLIC pour y accéder depuis n'importe où")
            print("  Ctrl+C pour arrêter\n")

            try:
                t.join()
            except KeyboardInterrupt:
                ngrok.kill()
                print("\n  Serveur arrêté.")

        except ImportError:
            print(bar)
            print("  ⚠  pyngrok manquant — lancez d'abord :")
            print("     pip install pyngrok")
            print(bar)
        except Exception as e:
            print(f"  ⚠  Tunnel échoué ({e})")
            print(f"     Lancement en local : http://localhost:{PORT}")
            print(bar)
            app.run(host='0.0.0.0', port=PORT, debug=True)
