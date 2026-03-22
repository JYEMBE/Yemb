import streamlit as st
import pandas as pd
import datetime
import wikipedia
import hashlib
import bcrypt
import sqlite3
import re

# Configuration de la page (Mobile Friendly)
st.set_page_config(
    page_title="BUSHMO - Révision Intelligente",
    page_icon="📚",
    layout="centered",
    initial_sidebar_state="auto"
)

# --- STYLES CSS (Design & Esthétique) ---
def local_css(file_name):
    with open(file_name) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# Injection CSS directe pour éviter les fichiers externes
st.markdown("""
<style>
    /* Palette de couleurs */
    :root {
        --primary-color: #A8D8EA; /* Bleu clair */
        --secondary-color: #AA96DA; /* Lavande */
        --accent-color: #FCBAD3; /* Rose pastel */
        --text-color: #333;
        --bg-color: #F0F5F9;
        --button-color: #FF9F45; /* Orange vif */
    }
    
    body {
        background-color: var(--bg-color);
        font-family: 'Roboto', sans-serif;
    }
    
    .main {
        background-color: var(--bg-color);
    }
    
    h1, h2, h3 {
        color: #2C3E50;
        font-family: 'Open Sans', sans-serif;
    }
    
    .stButton>button {
        background-color: var(--button-color);
        color: white;
        border-radius: 20px;
        padding: 10px 24px;
        font-weight: bold;
        border: none;
        transition: all 0.3s ease;
    }
    
    .stButton>button:hover {
        background-color: #E67E22;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    
    .card {
        background-color: white;
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        margin-bottom: 15px;
        border-left: 5px solid var(--secondary-color);
    }
    
    .notification-badge {
        background-color: var(--button-color);
        color: white;
        padding: 5px 10px;
        border-radius: 50%;
        font-weight: bold;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E6E6E6;
    }
    
    .date-label {
        color: #7F8C8D;
        font-size: 0.9em;
    }
    
</style>
""", unsafe_allow_html=True)

# --- BASE DE DONNÉES SQLITE ---
def init_db():
    conn = sqlite3.connect('bushmo_db.db')
    c = conn.cursor()
    
    # Table utilisateurs
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  username TEXT UNIQUE, 
                  password TEXT,
                  accepted_terms INTEGER)''')
    
    # Table cours
    c.execute('''CREATE TABLE IF NOT EXISTS courses
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  user_id INTEGER,
                  subject TEXT,
                  topic TEXT,
                  date_added TEXT,
                  exam_date TEXT,
                  FOREIGN KEY(user_id) REFERENCES users(id))''')
    
    # Table dictionnaire (Cache)
    c.execute('''CREATE TABLE IF NOT EXISTS dictionary
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  term TEXT UNIQUE, 
                  definition TEXT,
                  example TEXT)''')
    
    conn.commit()
    conn.close()

init_db()

# --- FONCTIONS UTILITAIRES ---
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def calculate_study_dates(date_added_str, exam_date_str=None):
    fmt = "%Y-%m-%d"
    date_added = datetime.datetime.strptime(date_added_str, fmt).date()
    
    # Algorithme Wozniak simplifié : J, J+4, J+16, J+35
    sessions = [
        date_added, # Jour même
        date_added + datetime.timedelta(days=4),
        date_added + datetime.timedelta(days=16),
        date_added + datetime.timedelta(days=35)
    ]
    
    # Préparation Examens (si date renseignée)
    exam_sessions = []
    if exam_date_str:
        try:
            exam_date = datetime.datetime.strptime(exam_date_str, fmt).date()
            if exam_date > date_added:
                # J-90 (3 mois), J-14 (2 sem), J-7 (1 sem)
                exam_sessions = [
                    exam_date - datetime.timedelta(days=90),
                    exam_date - datetime.timedelta(days=14),
                    exam_date - datetime.timedelta(days=7)
                ]
        except:
            pass
            
    return sorted(list(set(sessions + exam_sessions)))

# --- CONTENU DU DICTIONNAIRE ---
def get_dictionary_content():
    return [
        ("Vecteur", "Un vecteur est un objet mathématique défini par une direction, un sens et une norme.", "En physique, la vitesse est un vecteur : elle a une direction, un sens et une valeur (norme) en km/h."),
        ("Atome", "L'atome est la plus petite partie d'un corps simple pouvant se combiner chimiquement.", "Un atome de carbone contient 6 protons."),
        ("pH", "Le pH est une mesure de l'acidité ou de la basicité d'une solution.", "Un pH inférieur à 7 indique une solution acide, comme le jus de citron."),
        ("Dérivée", "La dérivée d'une fonction représente la variation instantanée de cette fonction.", "La dérivée de f(x)=x² est f'(x)=2x."),
        ("Mole", "La mole est l'unité de quantité de matière. Une mole contient 6,022 x 10^23 entités.", "Une mole d'eau pèse environ 18 grammes."),
        ("Force de Laplace", "Force électromagnétique exercée sur un conducteur parcouru par un courant et placé dans un champ magnétique.", "F = I * l * B * sin(alpha)"),
        ("Théorème de Pythagore", "Dans un triangle rectangle, le carré de l'hypoténuse est égal à la somme des carrés des côtés opposés.", "Si a et b sont les côtés, c l'hypoténuse : a² + b² = c².")
    ]

# Initialisation du dictionnaire
def populate_dictionary():
    conn = sqlite3.connect('bushmo_db.db')
    c = conn.cursor()
    data = get_dictionary_content()
    for term, defi, ex in data:
        try:
            c.execute("INSERT INTO dictionary (term, definition, example) VALUES (?, ?, ?)", (term, defi, ex))
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    conn.close()

populate_dictionary()

# --- INTERFACE UTILISATEUR ---

def app_login():
    st.title("📚 BUSHMO")
    st.markdown("<h3 style='text-align: center; color: #555;'>Révision Espacée & Efficacité</h3>", unsafe_allow_html=True)
    st.write("")
    
    menu = ["Connexion", "Créer un compte"]
    choice = st.selectbox("Menu", menu, label_visibility="collapsed")
    
    if choice == "Créer un compte":
        st.subheader("Nouveau Compte")
        new_user = st.text_input("Nom d'utilisateur")
        new_password = st.text_input("Mot de passe", type='password')
        
        if st.button("S'inscrire"):
            if new_user and new_password:
                conn = sqlite3.connect('bushmo_db.db')
                c = conn.cursor()
                try:
                    hashed = hash_password(new_password)
                    c.execute("INSERT INTO users (username, password, accepted_terms) VALUES (?, ?, 0)", (new_user, hashed))
                    conn.commit()
                    st.success("Compte créé ! Veuillez vous connecter.")
                except sqlite3.IntegrityError:
                    st.warning("Ce nom d'utilisateur existe déjà.")
                conn.close()
            else:
                st.warning("Veuillez remplir tous les champs.")

    else:
        st.subheader("Connexion")
        username = st.text_input("Nom d'utilisateur")
        password = st.text_input("Mot de passe", type='password')
        
        if st.button("Se connecter"):
            conn = sqlite3.connect('bushmo_db.db')
            c = conn.cursor()
            c.execute("SELECT * FROM users WHERE username = ?", (username,))
            user_data = c.fetchone()
            conn.close()
            
            if user_data and verify_password(password, user_data[2]):
                st.session_state['user_id'] = user_data[0]
                st.session_state['username'] = user_data[1]
                st.session_state['accepted_terms'] = user_data[3]
                st.rerun()
            else:
                st.error("Identifiants incorrects")

def terms_and_conditions():
    st.title("⚖️ Conditions d'Utilisation")
    
    with st.expander("Lire les conditions générales", expanded=True):
        st.markdown("""
        **1. Acceptation des termes**
        En utilisant BUSHMO, vous acceptez ces conditions.
        
        **2. Propriété Intellectuelle**
        Cette application a été conçue et développée par **Jules Yembe**.
        Contact : julesyembe@gmail.com
        
        **3. Collecte des données**
        BUSHMO collecte uniquement les données nécessaires au fonctionnement de votre compte (nom d'utilisateur, cours, progression). 
        Ces données ne sont pas revendues à des tiers. Elles sont stockées localement sur le serveur de déploiement.
        L'auteur (Jules Yembe) ne peut être tenu responsable des pertes de données ou de l'utilisation détournée de l'application.
        
        **4. Utilisation du service**
        L'application est fournie "telle quelle" pour aider à la révision. Elle ne garantit pas la réussite scolaire qui dépend de l'effort de l'utilisateur.
        """)
        
        agree = st.checkbox("J'accepte les conditions d'utilisation et la politique de confidentialité.")
        
        if st.button("Valider et continuer"):
            if agree:
                conn = sqlite3.connect('bushmo_db.db')
                c = conn.cursor()
                c.execute("UPDATE users SET accepted_terms = 1 WHERE id = ?", (st.session_state['user_id'],))
                conn.commit()
                conn.close()
                st.session_state['accepted_terms'] = 1
                st.rerun()
            else:
                st.warning("Vous devez accepter les conditions pour utiliser l'application.")

def main_app():
    # Sidebar Navigation
    st.sidebar.markdown(f"### 👤 {st.session_state['username']}")
    menu = st.sidebar.radio("Navigation", ["🏠 Ma Journée", "📖 Mes Cours", "🔬 Dictionnaire", "💡 Conseils", "🚪 Déconnexion"])
    
    if menu == "🚪 Déconnexion":
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

    elif menu == "🏠 Ma Journée":
        st.header("🏠 Ma Journée")
        today = datetime.date.today()
        st.markdown(f"<h4 style='color:#555;'>Date : {today.strftime('%A %d %B %Y')}</h4>", unsafe_allow_html=True)
        
        st.subheader("📅 Révisions du jour")
        conn = sqlite3.connect('bushmo_db.db')
        c = conn.cursor()
        c.execute("SELECT id, subject, topic FROM courses WHERE user_id = ?", (st.session_state['user_id'],))
        courses = c.fetchall()
        
        study_today = []
        upcoming_dates = []
        
        for course in courses:
            c_id, subj, topic = course
            # Récupérer les dates depuis le tableau de calcul
            # Pour simplifier, on recalcule ou on stocke les dates. Ici on recalcule pour la démo
            # Note: Dans une version prod, il faudrait une table 'study_sessions'
            c.execute("SELECT date_added, exam_date FROM courses WHERE id=?", (c_id,))
            info = c.fetchone()
            if info:
                dates = calculate_study_dates(info[0], info[1])
                for d in dates:
                    if d == today:
                        study_today.append((subj, topic))
                    elif d > today:
                        upcoming_dates.append((d, subj, topic))
        
        conn.close()
        
        if study_today:
            for subj, topic in study_today:
                st.markdown(f"""
                <div class="card">
                    <h4>{subj}</h4>
                    <p>{topic}</p>
                    <span class="notification-badge">À réviser aujourd'hui</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("Aucune révision prévue pour aujourd'hui. Profitez-en pour avancer !")
            
        st.subheader("🔭 À venir")
        # Trier par date
        upcoming_dates.sort(key=lambda x: x[0])
        
        if upcoming_dates:
            # Afficher seulement les 3 prochaines
            for d, subj, topic in upcoming_dates[:3]:
                st.markdown(f"""
                <div style="background:#fff; padding:10px; border-radius:10px; margin-bottom:5px; border-left: 3px solid #AA96DA;">
                    <b>{d.strftime('%d/%m/%Y')}</b> - {subj} : {topic}
                </div>
                """, unsafe_allow_html=True)
        else:
            st.write("Aucune session future programmée.")

    elif menu == "📖 Mes Cours":
        st.header("📝 Gestion des Cours")
        
        with st.expander("➕ Ajouter un nouveau cours", expanded=False):
            with st.form("course_form"):
                # Suppression du menu déroulant -> Saisie libre
                subject = st.text_input("Matière (ex: Mathématiques, Physique...)")
                topic = st.text_input("Sujet du cours (ex: Les intégrales, Optique...)")
                date_added = st.date_input("Date du cours", datetime.date.today())
                exam_date = st.date_input("Date de l'examen (Optionnel)", value=None)
                
                submit = st.form_submit_button("Enregistrer le cours")
                
                if submit:
                    if subject and topic:
                        conn = sqlite3.connect('bushmo_db.db')
                        c = conn.cursor()
                        c.execute("INSERT INTO courses (user_id, subject, topic, date_added, exam_date) VALUES (?, ?, ?, ?, ?)",
                                  (st.session_state['user_id'], subject, topic, str(date_added), str(exam_date) if exam_date else None))
                        conn.commit()
                        conn.close()
                        st.success("Cours enregistré ! Dates de révision calculées.")
                        st.rerun()
                    else:
                        st.error("Veuillez remplir la matière et le sujet.")
        
        st.subheader("📚 Liste de mes cours")
        conn = sqlite3.connect('bushmo_db.db')
        c = conn.cursor()
        c.execute("SELECT id, subject, topic, date_added, exam_date FROM courses WHERE user_id = ?", (st.session_state['user_id'],))
        rows = c.fetchall()
        conn.close()
        
        for r in rows:
            c_id, subj, topic, d_added, d_exam = r
            dates = calculate_study_dates(d_added, d_exam)
            dates_str = [d.strftime('%d/%m/%Y') for d in dates]
            
            with st.container():
                st.markdown(f"""
                <div class="card">
                    <h4 style="color:#2C3E50;">{subj} : {topic}</h4>
                    <p class="date-label">Ajouté le {d_added} | Examen : {d_exam if d_exam else 'Non défini'}</p>
                    <p><b>📅 Sessions d'étude programmées :</b><br>
                    {", ".join(dates_str)}</p>
                </div>
                """, unsafe_allow_html=True)

    elif menu == "🔬 Dictionnaire":
        st.header("🔬 Aide-Mémoire Scientifique")
        search_term = st.text_input("Rechercher une notion (Maths, Physique, Chimie)...", placeholder="Ex: Atome, Dérivée, pH...")
        
        if search_term:
            conn = sqlite3.connect('bushmo_db.db')
            c = conn.cursor()
            # Recherche dans la base locale
            c.execute("SELECT definition, example FROM dictionary WHERE term LIKE ?", ('%'+search_term+'%',))
            result = c.fetchone()
            
            if result:
                st.markdown(f"""
                <div class="card">
                    <h3 style="color:#2C3E50;">{search_term.capitalize()}</h3>
                    <p><b>Définition :</b> {result[0]}</p>
                    <p><i>Exemple : {result[1]}</i></p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("🔍 Non trouvé dans la base locale. Recherche sur Internet (Wikipedia)...")
                try:
                    # Recherche Internet via Wikipedia API
                    wikipedia.set_lang("fr")
                    result_wiki = wikipedia.summary(search_term, sentences=3)
                    url_wiki = wikipedia.page(search_term).url
                    
                    st.markdown(f"""
                    <div class="card" style="border-left-color: #FF9F45;">
                        <h3 style="color:#2C3E50;">{search_term.capitalize()} (Source : Internet)</h3>
                        <p>{result_wiki}</p>
                        <a href="{url_wiki}" target="_blank">Lire plus sur Wikipedia</a>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Option pour enrichir la base
                    if st.button("Ajouter à mon dictionnaire personnel"):
                        c.execute("INSERT INTO dictionary (term, definition, example) VALUES (?, ?, ?)", 
                                  (search_term.capitalize(), result_wiki, "Voir lien Wikipedia"))
                        conn.commit()
                        st.success("Notion ajoutée !")
                        
                except wikipedia.exceptions.PageError:
                    st.error("Aucune définition trouvée même sur Internet.")
                except Exception as e:
                    st.error(f"Erreur de connexion : {e}")
            conn.close()

    elif menu == "💡 Conseils":
        st.header("💡 Conseils & Bonnes Pratiques")
        
        st.markdown("""
        <div class="card">
            <h3>📖 Notre Méthode : La Répétition Espacée</h3>
            <p>Le programme d'espacement de BUSHMO est inspiré des travaux de <b>Piotr Wozniak</b> sur la mémoire à long terme. 
            Contrairement au "par cœur" intensif, l'espacement permet de lutter contre la courbe de l'oubli en révisant 
            juste avant que l'information ne soit oubliée.</p>
            <ul>
                <li><b>Jour J :</b> Première impression.</li>
                <li><b>J+4 :</b> Consolidation.</li>
                <li><b>J+16 :</b> Ancrage.</li>
                <li><b>J+35 :</b> Mémorisation à long terme.</li>
            </ul>
        </div>
        
        <div class="card">
            <h3>🧠 Comment bien lire pour assimiler ?</h3>
            <p>Ne lisez pas passivement. Utilisez la méthode <b>SQ3R</b> :</p>
            <ol>
                <li><b>Survoler</b> : Regardez les titres et résumés.</li>
                <li><b>Questions</b> : Transformez les titres en questions.</li>
                <li><b>Lire</b> : Cherchez les réponses à vos questions.</li>
                <li><b>Réciter</b> : Mettez le livre de côté et reformulez.</li>
                <li><b>Réviser</b> : Relisez vos notes (c'est là que BUSHMO intervient !).</li>
            </ol>
        </div>
        
        <div class="card">
            <h3>🏋️ S'exercer pour maîtriser un sujet</h3>
            <p>Pour maîtriser n'importe quel sujet en peu de temps :</p>
            <ul>
                <li><b>Loi de Pareto (80/20)</b> : Identifiez les 20% des concepts qui sont utilisés dans 80% des exercices.</li>
                <li><b>Pratique délibérée</b> : Ne refaites pas ce que vous savez déjà. Concentrez-vous sur vos points faibles.</li>
                <li><b>Test fréquent</b> : Il est plus efficace de se tester (sans notes) que de relire le cours.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

# --- LOGIQUE PRINCIPALE ---
def main():
    if 'user_id' not in st.session_state:
        app_login()
    else:
        if st.session_state.get('accepted_terms') != 1:
            terms_and_conditions()
        else:
            main_app()

if __name__ == "__main__":
    main()