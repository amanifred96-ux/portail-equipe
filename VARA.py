import tkinter as tk
from tkinter import ttk, messagebox
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

# --- CONFIGURATION DE LA BASE DE DONNÉES (SQLAlchemy) ---

# Définition de la base
Base = declarative_base()
DB_NAME = 'fred_amani_inventaire.db'

class Fournisseur(Base):
    __tablename__ = 'fournisseurs'
    id = Column(Integer, primary_key=True)
    nom = Column(String(100), nullable=False, unique=True)
    contact = Column(String(100))
    ville = Column(String(50))
    
    # Relation : Un fournisseur peut avoir plusieurs produits
    produits = relationship("Produit", back_populates="fournisseur")
    
    def __repr__(self):
        # Utilisation d'un f-string pour l'affichage interne
        return f"<Fournisseur(nom='{self.nom}')>"

class Produit(Base):
    __tablename__ = 'produits'
    id = Column(Integer, primary_key=True)
    nom = Column(String(100), nullable=False)
    categorie = Column(String(50), default='Divers')
    stock_actuel = Column(Integer, default=0)
    prix_achat = Column(Float, default=0.0)
    devise = Column(String(5), default='XOF')
    prix_en_xof = Column(Float, default=0.0) # Prix converti (basé sur le taux saisi)
    fournisseur_id = Column(Integer, ForeignKey('fournisseurs.id'))
    code_barres = Column(String(50), unique=True, nullable=True) 
    photo_produit_path = Column(String, nullable=True)
    seuil_alerte = Column(Integer, default=5)
    date_ajout = Column(DateTime, default=datetime.now)
    
    # Relation : Un produit appartient à un fournisseur
    fournisseur = relationship("Fournisseur", back_populates="produits")
    
class Mouvement(Base):
    __tablename__ = 'mouvements'
    id = Column(Integer, primary_key=True)
    produit_id = Column(Integer, ForeignKey('produits.id'))
    type = Column(String(10), nullable=False) # 'Entrée' ou 'Sortie'
    quantite = Column(Integer, nullable=False)
    stock_apres = Column(Integer, nullable=False)
    date = Column(DateTime, default=datetime.now)
    commentaire = Column(Text, nullable=True)
    
    produit = relationship("Produit")
    
# Initialisation de la BDD
engine = create_engine(f'sqlite:///{DB_NAME}')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

# --- APPLICATION TKINTER ---

class FredAmaniApp(tk.Tk):
    def __init__(self):
        super().__init__()
        # Utilisation d'un f-string pour le titre
        self.title(f"FRED AMANI APPLICATION - Gestion d'Inventaire")
        self.geometry("1200x700")
        
        # Configuration de la session de BDD
        self.session = Session()
        
        # Style pour une interface plus moderne (ttk)
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure("TButton", padding=6, relief="flat", background="#ccc")
        style.configure("Treeview.Heading", font=('Arial', 10, 'bold'))

        self.create_main_layout()
        self.load_products()

    def create_main_layout(self):
        # 1. Menu et Commandes (Zone Gauche)
        command_frame = ttk.Frame(self, padding="10")
        command_frame.pack(side="left", fill="y")
        
        ttk.Label(command_frame, text="COMMANDES", font=('Arial', 14, 'bold')).pack(pady=10)
        
        ttk.Button(command_frame, text="➕ Ajouter Produit", command=self.open_add_product_window).pack(fill="x", pady=5)
        
        # Utilisation de f-strings dans les messages d'information
        ttk.Button(command_frame, text="⬆️ Entrée de Stock", command=lambda: messagebox.showinfo("Info", f"Fonctionnalité Entrée de Stock à implémenter.")).pack(fill="x", pady=5)
        ttk.Button(command_frame, text="⬇️ Sortie de Stock", command=lambda: messagebox.showinfo("Info", f"Fonctionnalité Sortie de Stock à implémenter.")).pack(fill="x", pady=5)
        ttk.Separator(command_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Button(command_frame, text="📊 Rapports & Analyse", command=lambda: messagebox.showinfo("Info", f"Fonctionnalité Rapports & Analyse à implémenter.")).pack(fill="x", pady=5)
        
        # 2. Tableau Principal et Dashboard (Zone Droite)
        main_content_frame = ttk.Frame(self, padding="10")
        main_content_frame.pack(side="right", fill="both", expand=True)
        
        # Zone des Alertes
        self.alert_label = tk.Label(main_content_frame, text="✅ Système OK. Aucune alerte de stock bas.", bg="#d4edda", fg="#155724", font=('Arial', 10, 'bold'), padx=10, pady=5)
        self.alert_label.pack(fill="x", pady=5)
        
        ttk.Label(main_content_frame, text="INVENTAIRE ACTUEL", font=('Arial', 16, 'bold')).pack(pady=10)
        
        # Création du Treeview (Tableau des produits)
        self.tree = ttk.Treeview(main_content_frame, columns=("ID", "Nom", "Catégorie", "Stock", "Prix Achat (XOF)", "Seuil", "Fournisseur"), show="headings")
        self.tree.pack(fill="both", expand=True)

        # Définition des colonnes
        self.tree.heading("ID", text="ID", anchor="center")
        self.tree.heading("Nom", text="Nom du Produit", anchor="w")
        self.tree.heading("Catégorie", text="Catégorie", anchor="w")
        self.tree.heading("Stock", text="Stock", anchor="center")
        self.tree.heading("Prix Achat (XOF)", text="Prix XOF", anchor="e")
        self.tree.heading("Seuil", text="Seuil", anchor="center")
        self.tree.heading("Fournisseur", text="Fournisseur", anchor="w")
        
        # Configuration des largeurs
        self.tree.column("ID", width=30, anchor="center")
        self.tree.column("Nom", width=250, anchor="w")
        self.tree.column("Stock", width=70, anchor="center")
        self.tree.column("Prix Achat (XOF)", width=100, anchor="e")
        self.tree.column("Seuil", width=70, anchor="center")
        
    def load_products(self):
        """Charge tous les produits de la BDD et les affiche dans le Treeview."""
        # Efface les entrées précédentes
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        products = self.session.query(Produit).all()
        
        # Vérification des alertes (Fonction simple)
        alertes = []
        
        for prod in products:
            fourn_nom = prod.fournisseur.nom if prod.fournisseur else "N/A"
            
            # Application de la règle de couleur (Seuil d'alerte)
            tag = ''
            if prod.stock_actuel <= prod.seuil_alerte:
                tag = 'alerte' # Défini plus bas
                # Utilisation d'un f-string pour l'alerte
                alertes.append(f"Stock bas pour {prod.nom} ({prod.stock_actuel} restant)!")
            
            self.tree.insert("", tk.END, values=(
                prod.id, 
                prod.nom, 
                prod.categorie, 
                prod.stock_actuel, 
                f"{prod.prix_en_xof:,.0f}", # f-string pour le formatage du nombre (ex: 12,500)
                prod.seuil_alerte, 
                fourn_nom
            ), tags=(tag,))
        
        # Configuration du tag de couleur
        self.tree.tag_configure('alerte', background='#f8d7da', foreground='#721c24')
        
        # Mise à jour du bandeau d'alerte principal (f-string)
        if alertes:
            self.alert_label.config(text=f"🚨 ALERTE(S) : {len(alertes)} produits en stock bas ! Voir tableau.", bg="#f8d7da", fg="#721c24")
        else:
            self.alert_label.config(text="✅ Système OK. Aucune alerte de stock bas.", bg="#d4edda", fg="#155724")


    # --- GESTION DES FOURNISSEURS ---
    def get_or_create_fournisseur(self, nom_fournisseur):
        """Vérifie si le fournisseur existe, sinon le crée."""
        fournisseur = self.session.query(Fournisseur).filter_by(nom=nom_fournisseur).first()
        if not fournisseur:
            fournisseur = Fournisseur(nom=nom_fournisseur)
            self.session.add(fournisseur)
            self.session.commit()
            # Utilisation d'un f-string dans la console
            print(f"Nouveau fournisseur créé : {nom_fournisseur}")
        return fournisseur

    # --- FENÊTRE D'AJOUT DE PRODUIT ---
    def open_add_product_window(self):
        """Ouvre une nouvelle fenêtre pour ajouter un produit."""
        add_win = tk.Toplevel(self)
        add_win.title(f"Ajouter un Nouveau Produit")
        add_win.geometry("500x550")
        
        frame = ttk.Frame(add_win, padding="15")
        frame.pack(fill="both", expand=True)

        labels = ["Nom du Produit:", "Catégorie:", "Stock Initial:", "Prix Achat:", "Devise (ex: USD):", "Taux de Conversion (XOF/Devise):", "Fournisseur:", "Seuil d'Alerte:"]
        entries = {}
        
        for i, text in enumerate(labels):
            ttk.Label(frame, text=text).grid(row=i, column=0, sticky="w", pady=5)
            entry = ttk.Entry(frame, width=40)
            entry.grid(row=i, column=1, pady=5, padx=10)
            entries[text] = entry
            
        # Valeurs par défaut pour l'exemple
        entries["Stock Initial:"].insert(0, "0")
        entries["Prix Achat:"].insert(0, "0.0")
        entries["Devise (ex: USD):"].insert(0, "USD")
        entries["Taux de Conversion (XOF/Devise):"].insert(0, "650") 
        entries["Seuil d'Alerte:"].insert(0, "5")

        ttk.Button(frame, text="💾 Enregistrer le Produit", 
                   command=lambda: self.save_product(add_win, entries)).grid(row=len(labels), columnspan=2, pady=20)
        
    def save_product(self, window, entries):
        """Récupère les données du formulaire et enregistre le produit."""
        
        try:
            nom = entries["Nom du Produit:"].get()
            categorie = entries["Catégorie:"].get() or 'Divers'
            # Utilisation d'expressions plus sûres pour la conversion de chaînes vides
            stock_initial = int(entries["Stock Initial:"].get() or '0')
            prix_achat = float(entries["Prix Achat:"].get() or '0.0')
            devise = entries["Devise (ex: USD):"].get().upper() or 'XOF'
            taux_conversion = float(entries["Taux de Conversion (XOF/Devise):"].get() or '1.0')
            nom_fournisseur = entries["Fournisseur:"].get() or 'Inconnu'
            seuil_alerte = int(entries["Seuil d'Alerte:"].get() or '5')
            
            if not nom:
                messagebox.showerror("Erreur de Saisie", f"Le nom du produit est obligatoire.")
                return

            # 1. Calcul du prix en XOF
            if devise == 'XOF' or taux_conversion == 1.0:
                 prix_xof = prix_achat
            else:
                 prix_xof = prix_achat * taux_conversion
            
            # 2. Récupérer/Créer le fournisseur
            fournisseur = self.get_or_create_fournisseur(nom_fournisseur)

            # 3. Création du nouveau produit
            nouveau_produit = Produit(
                nom=nom,
                categorie=categorie,
                stock_actuel=stock_initial,
                prix_achat=prix_achat,
                devise=devise,
                prix_en_xof=prix_xof,
                fournisseur_id=fournisseur.id,
                seuil_alerte=seuil_alerte,
            )
            
            self.session.add(nouveau_produit)
            self.session.commit()
            
            # 4. Enregistrement du mouvement initial (pour l'historique)
            if stock_initial > 0:
                mouvement_initial = Mouvement(
                    produit_id=nouveau_produit.id,
                    type='Entrée',
                    quantite=stock_initial,
                    stock_apres=stock_initial,
                    commentaire=f'Stock initial à la création du produit' # f-string
                )
                self.session.add(mouvement_initial)
                self.session.commit()
            
            # Utilisation d'un f-string pour le message de succès
            messagebox.showinfo("Succès", f"Produit '{nom}' ajouté avec succès! Prix en XOF: {prix_xof:,.0f}")
            window.destroy()
            self.load_products() # Rafraîchir l'affichage
            
        except ValueError:
            messagebox.showerror("Erreur de Format", f"Veuillez vérifier les champs numériques (Stock, Prix, Taux, Seuil).")
        except Exception as e:
            # Utilisation d'un f-string pour afficher l'erreur
            messagebox.showerror("Erreur BDD", f"Une erreur s'est produite: {e}")

if __name__ == "__main__":
    app = FredAmaniApp()
    app.mainloop()
