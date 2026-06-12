# 🎓 EduPlatform — LMS en Python/Flask

Plateforme de gestion de l'apprentissage (LMS) construite avec Python Flask et SQLite.

## 🚀 Installation rapide

```bash
# 1. Cloner / décompresser le projet
cd lms

# 2. Créer un environnement virtuel (recommandé)
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Lancer l'application
python app.py
```

Ouvrir → http://localhost:5000

## 🔑 Comptes de démonstration

| Rôle       | Email                | Mot de passe  |
|------------|----------------------|---------------|
| Admin      | admin@lms.com        | admin123      |
| Formateur  | martin@lms.com       | martin123     |
| Étudiant   | alice@lms.com        | student123    |

## 📦 Structure du projet

```
lms/
├── app.py              ← Application Flask + toutes les routes
├── lms.db              ← Base de données SQLite (créée au 1er lancement)
├── requirements.txt
├── templates/
│   ├── base.html       ← Layout principal (sidebar + topbar)
│   ├── login.html
│   ├── dashboard.html
│   ├── courses.html
│   ├── course_detail.html
│   ├── course_form.html
│   ├── students.html
│   ├── student_detail.html
│   ├── quizzes.html
│   └── quiz_detail.html
└── static/
    ├── css/style.css   ← Design system complet
    └── js/main.js      ← Interactions dynamiques
```

## ✨ Fonctionnalités

### 📊 Tableau de bord
- Statistiques globales (cours, apprenants, inscriptions, taux de complétion)
- Cours et apprenants récents
- Graphique de progression par cours

### 📚 Gestion des cours
- Créer / modifier / supprimer des cours
- Filtrer par catégorie, recherche textuelle
- Ajouter des leçons (texte, vidéo, PDF, quiz)
- Voir les apprenants inscrits et leur progression

### 👥 Gestion des apprenants
- Liste avec progression moyenne
- Fiche individuelle : inscriptions, quiz, progression
- Inscrire un apprenant à un cours
- Modifier la progression via un slider

### ✏️ Quiz & Évaluations
- Créer des quiz par cours
- Ajouter des questions QCM avec 4 réponses possibles
- Passer les quiz et voir les résultats
- Statistiques : score moyen, taux de réussite

## 🛠 Technologies

- **Backend** : Python 3.8+ · Flask 3.x
- **Base de données** : SQLite (via sqlite3 standard)
- **Frontend** : HTML5 · CSS3 (variables, grid, flexbox) · JavaScript vanilla
- **Typographie** : Google Fonts (Sora + DM Sans)
- **Sécurité** : Werkzeug password hashing · Flask sessions

## 📈 Pour aller plus loin

- Ajouter l'upload de fichiers (vidéos, PDF) avec Flask-Uploads
- Système de certificats PDF avec ReportLab
- API REST avec Flask-RESTX
- Notifications email avec Flask-Mail
- Déploiement sur Railway / Render (gratuit)
