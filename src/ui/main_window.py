@"
"""
Interface utilisateur principale de UNICOPY-PRO
Optimisée pour Windows 10 Core 2 Duo
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
from datetime import datetime
import os

class UnicopyMainWindow:
    """Fenêtre principale"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.setup_window()
        self.setup_variables()
        self.setup_ui()
        self.setup_bindings()
        
        # File d'attente pour mises à jour UI
        self.update_queue = queue.Queue()
        
        # Moteur de copie
        self.engine = None
        
        # Détection matérielle
        self.detect_hardware()
    
    def setup_window(self):
        """Configure la fenêtre principale"""
        self.root.title("UNICOPY-PRO 2024")
        self.root.geometry("800x600")
        
        # Empêche le redimensionnement trop petit
        self.root.minsize(600, 400)
        
        # Icône (si disponible)
        try:
            icon_path = "resources/icons/unicopy.ico"
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
        except:
            pass
        
        # Style
        self.root.option_add('*tearOff', False)
    
    def setup_variables(self):
        """Initialise les variables TKinter"""
        self.source_path = tk.StringVar()
        self.dest_path = tk.StringVar()
        self.progress_value = tk.DoubleVar(value=0.0)
        
        # Options
        self.verify_integrity = tk.BooleanVar(value=True)
        self.preserve_metadata = tk.BooleanVar(value=True)
        self.buffer_size = tk.StringVar(value="32")
        
        # Labels dynamiques
        self.status_text = tk.StringVar(value="Prêt")
        self.speed_text = tk.StringVar(value="Vitesse: --")
        self.time_text = tk.StringVar(value="Temps restant: --")
        self.files_text = tk.StringVar(value="Fichiers: 0/0")
    
    def setup_ui(self):
        """Configure l'interface utilisateur"""
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # ========== PARTIE SUPÉRIEURE ==========
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Logo/Titre
        title_frame = ttk.Frame(top_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(
            title_frame, 
            text="UNICOPY-PRO 2024", 
            font=('Arial', 16, 'bold')
        ).pack(side=tk.LEFT)
        
        # Info matérielle
        self.hardware_label = ttk.Label(
            title_frame, 
            text="", 
            font=('Arial', 9)
        )
        self.hardware_label.pack(side=tk.RIGHT)
        
        # ========== CHAMPS SOURCE/DESTINATION ==========
        path_frame = ttk.LabelFrame(main_frame, text="Chemin des fichiers", padding="10")
        path_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Source
        ttk.Label(path_frame, text="Source:").grid(row=0, column=0, sticky=tk.W, pady=5)
        source_entry = ttk.Entry(path_frame, textvariable=self.source_path, width=50)
        source_entry.grid(row=0, column=1, sticky=tk.EW, padx=(5, 0), pady=5)
        ttk.Button(path_frame, text="Parcourir...", 
                  command=self.browse_source).grid(row=0, column=2, padx=(5, 0), pady=5)
        
        # Destination
        ttk.Label(path_frame, text="Destination:").grid(row=1, column=0, sticky=tk.W, pady=5)
        dest_entry = ttk.Entry(path_frame, textvariable=self.dest_path, width=50)
        dest_entry.grid(row=1, column=1, sticky=tk.EW, padx=(5, 0), pady=5)
        ttk.Button(path_frame, text="Parcourir...", 
                  command=self.browse_dest).grid(row=1, column=2, padx=(5, 0), pady=5)
        
        # Configuration des poids de colonnes
        path_frame.columnconfigure(1, weight=1)
        
        # ========== OPTIONS ==========
        options_frame = ttk.LabelFrame(main_frame, text="Options", padding="10")
        options_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Cases à cocher
        ttk.Checkbutton(
            options_frame, 
            text="Vérifier l'intégrité des fichiers", 
            variable=self.verify_integrity
        ).grid(row=0, column=0, sticky=tk.W, pady=2)
        
        ttk.Checkbutton(
            options_frame, 
            text="Préserver les métadonnées", 
            variable=self.preserve_metadata
        ).grid(row=0, column=1, sticky=tk.W, pady=2, padx=20)
        
        # Taille du buffer
        ttk.Label(options_frame, text="Taille buffer (KB):").grid(row=1, column=0, sticky=tk.W, pady=5)
        buffer_combo = ttk.Combobox(
            options_frame, 
            textvariable=self.buffer_size,
            values=["16", "32", "64", "128"],
            width=10,
            state="readonly"
        )
        buffer_combo.grid(row=1, column=1, sticky=tk.W, pady=5, padx=(5, 0))
        
        # ========== PROGRESSION ==========
        progress_frame = ttk.LabelFrame(main_frame, text="Progression", padding="10")
        progress_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Barre de progression
        self.progress_bar = ttk.Progressbar(
            progress_frame, 
            variable=self.progress_value,
            maximum=100,
            length=400
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))
        
        # Labels d'information
        info_frame = ttk.Frame(progress_frame)
        info_frame.pack(fill=tk.X)
        
        ttk.Label(info_frame, textvariable=self.status_text).pack(side=tk.LEFT)
        ttk.Label(info_frame, textvariable=self.files_text).pack(side=tk.RIGHT)
        
        info_frame2 = ttk.Frame(progress_frame)
        info_frame2.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Label(info_frame2, textvariable=self.speed_text).pack(side=tk.LEFT)
        ttk.Label(info_frame2, textvariable=self.time_text).pack(side=tk.RIGHT)
        
        # ========== BOUTONS ==========
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Bouton Démarrer
        self.start_button = ttk.Button(
            button_frame,
            text="Démarrer la copie",
            command=self.start_copy,
            state=tk.NORMAL
        )
        self.start_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # Bouton Pause
        self.pause_button = ttk.Button(
            button_frame,
            text="Pause",
            command=self.toggle_pause,
            state=tk.DISABLED
        )
        self.pause_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # Bouton Annuler
        self.cancel_button = ttk.Button(
            button_frame,
            text="Annuler",
            command=self.cancel_copy,
            state=tk.DISABLED
        )
        self.cancel_button.pack(side=tk.LEFT)
        
        # Bouton Quitter à droite
        ttk.Button(
            button_frame,
            text="Quitter",
            command=self.root.quit
        ).pack(side=tk.RIGHT)
        
        # ========== JOURNAL ==========
        log_frame = ttk.LabelFrame(main_frame, text="Journal d'activité", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        # Zone de texte avec scrollbar
        text_frame = ttk.Frame(log_frame)
        text_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = tk.Text(text_frame, height=8, wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Ajoute un message de bienvenue
        self.log_message("UNICOPY-PRO 2024 démarré")
        self.log_message("Sélectionnez un dossier source et destination")
    
    def setup_bindings(self):
        """Configure les bindings clavier"""
        self.root.bind('<Control-o>', lambda e: self.browse_source())
        self.root.bind('<Control-d>', lambda e: self.browse_dest())
        self.root.bind('<F5>', lambda e: self.start_copy())
        self.root.bind('<Escape>', lambda e: self.cancel_copy())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
    
    def detect_hardware(self):
        """Détecte et affiche les informations matérielles"""
        try:
            import psutil
            
            cpu_count = psutil.cpu_count(logical=False)
            memory = psutil.virtual_memory()
            memory_gb = memory.total / (1024**3)
            
            info_text = f"CPU: {cpu_count} core(s) | RAM: {memory_gb:.1f} GB"
            self.hardware_label.config(text=info_text)
            
            self.log_message(f"Système détecté: {cpu_count} core(s), {memory_gb:.1f} GB RAM")
            
            # Ajuste automatiquement le buffer si RAM limitée
            if memory_gb < 4:
                self.buffer_size.set("32")
                self.log_message("Mémoire limitée détectée - Buffer réglé à 32KB")
            else:
                self.buffer_size.set("64")
                self.log_message("Mémoire suffisante détectée - Buffer réglé à 64KB")
                
        except Exception as e:
            self.log_message(f"Erreur détection matérielle: {e}")
    
    def browse_source(self):
        """Ouvre le dialogue pour sélectionner la source"""
        path = filedialog.askdirectory(title="Sélectionner le dossier source")
        if path:
            self.source_path.set(path)
            self.log_message(f"Source sélectionnée: {path}")
    
    def browse_dest(self):
        """Ouvre le dialogue pour sélectionner la destination"""
        path = filedialog.askdirectory(title="Sélectionner le dossier de destination")
        if path:
            self.dest_path.set(path)
            self.log_message(f"Destination sélectionnée: {path}")
    
    def start_copy(self):
        """Démarre le processus de copie"""
        source = self.source_path.get()
        dest = self.dest_path.get()
        
        # Validation
        if not source or not os.path.exists(source):
            messagebox.showerror("Erreur", "Veuillez sélectionner une source valide")
            return
        
        if not dest:
            messagebox.showerror("Erreur", "Veuillez sélectionner une destination")
            return
        
        # Vérifie que source et destination sont différentes
        if os.path.normpath(source) == os.path.normpath(dest):
            messagebox.showerror("Erreur", "La source et la destination doivent être différentes")
            return
        
        # Met à jour l'interface
        self.start_button.config(state=tk.DISABLED)
        self.pause_button.config(state=tk.NORMAL)
        self.cancel_button.config(state=tk.NORMAL)
        
        self.status_text.set("Copie en cours...")
        self.progress_value.set(0)
        
        # Log
        self.log_message(f"Démarrage copie: {source} -> {dest}")
        self.log_message(f"Options: Vérification={self.verify_integrity.get()}, Buffer={self.buffer_size.get()}KB")
        
        # Importe le moteur
        try:
            from src.core.unicopy_engine import UnicopyEngine, CopyJob
        except ImportError as e:
            messagebox.showerror("Erreur", f"Impossible d'importer le moteur: {e}")
            return
        
        # Crée le job de copie
        job = CopyJob(
            source=source,
            destination=dest,
            verify_integrity=self.verify_integrity.get(),
            preserve_metadata=self.preserve_metadata.get(),
            buffer_size_kb=int(self.buffer_size.get())
        )
        
        # Initialise le moteur
        self.engine = UnicopyEngine(max_threads=2)
        
        # Démarre la copie dans un thread séparé
        copy_thread = threading.Thread(
            target=self._run_copy,
            args=(job,),
            daemon=True
        )
        copy_thread.start()
        
        # Démarre la mise à jour de l'interface
        self.update_ui()
    
    def _run_copy(self, job):
        """Exécute la copie dans un thread séparé"""
        try:
            success = self.engine.start_copy(job)
            
            if success:
                self.queue_update('status', 'Copie terminée avec succès')
                self.queue_update('log', '✅ Copie terminée avec succès')
            else:
                self.queue_update('status', 'Copie terminée avec erreurs')
                self.queue_update('log', '⚠️ Copie terminée avec erreurs')
            
            # Réactive les boutons
            self.queue_update('buttons_reset', '')
            
        except Exception as e:
            error_msg = f"Erreur lors de la copie: {str(e)}"
            self.queue_update('error', error_msg)
            self.queue_update('buttons_reset', '')
    
    def toggle_pause(self):
        """Met en pause ou reprend la copie"""
        if self.engine:
            if self.engine.is_paused:
                self.engine.resume()
                self.pause_button.config(text="Pause")
                self.log_message("Copie reprise")
            else:
                self.engine.pause()
                self.pause_button.config(text="Reprendre")
                self.log_message("Copie en pause")
    
    def cancel_copy(self):
        """Annule la copie en cours"""
        if self.engine:
            self.engine.cancel()
            self.log_message("Copie annulée par l'utilisateur")
    
    def queue_update(self, update_type, data):
        """Ajoute une mise à jour à la file d'attente"""
        self.update_queue.put((update_type, data))
    
    def update_ui(self):
        """Met à jour l'interface utilisateur"""
        try:
            # Traite toutes les mises à jour en attente
            while True:
                try:
                    update_type, data = self.update_queue.get_nowait()
                    
                    if update_type == 'status':
                        self.status_text.set(data)
                    elif update_type == 'log':
                        self.log_message(data)
                    elif update_type == 'error':
                        messagebox.showerror("Erreur", data)
                        self.log_message(f"❌ {data}")
                    elif update_type == 'buttons_reset':
                        self.start_button.config(state=tk.NORMAL)
                        self.pause_button.config(state=tk.DISABLED)
                        self.cancel_button.config(state=tk.DISABLED)
                        self.pause_button.config(text="Pause")
                    
                except queue.Empty:
                    break
            
            # Met à jour les statistiques si un moteur est actif
            if self.engine and not self.engine.is_cancelled:
                stats = self.engine.get_stats()
                
                # Progression
                progress = stats.get_progress_percent()
                self.progress_value.set(progress)
                
                # Fichiers
                self.files_text.set(f"Fichiers: {stats.copied_files}/{stats.total_files}")
                
                # Vitesse
                if stats.speed_mbs > 0:
                    self.speed_text.set(f"Vitesse: {stats.speed_mbs:.1f} MB/s")
                
                # Temps restant
                remaining = stats.get_remaining_time()
                if remaining:
                    minutes = int(remaining // 60)
                    seconds = int(remaining % 60)
                    self.time_text.set(f"Temps restant: {minutes:02d}:{seconds:02d}")
                
                # Planifie la prochaine mise à jour
                self.root.after(100, self.update_ui)
            else:
                # Plus de moteur actif, arrête les mises à jour
                pass
                
        except Exception as e:
            print(f"Erreur mise à jour UI: {e}")
    
    def log_message(self, message: str):
        """Ajoute un message au journal"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        
        # Limite la taille du log
        if int(self.log_text.index('end-1c').split('.')[0]) > 1000:
            self.log_text.delete(1.0, 2.0)
    
    def run(self):
        """Lance l'application"""
        # Centre la fenêtre
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        
        # Lance la boucle principale
        self.root.mainloop()

# Point d'entrée pour tests
if __name__ == "__main__":
    print("Test de l'interface UNICOPY-PRO...")
    app = UnicopyMainWindow()
    app.run()
"@ | Out-File -FilePath src\ui\main_window.py -Encoding UTF8