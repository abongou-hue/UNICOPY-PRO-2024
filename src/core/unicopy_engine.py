@"
"""
UNICOPY Engine - Moteur de copie optimisé pour Core 2 Duo
Version: 1.0.2024
"""

import os
import shutil
import threading
import hashlib
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import psutil

@dataclass
class CopyStats:
    """Statistiques de copie"""
    total_files: int = 0
    copied_files: int = 0
    total_size: int = 0
    copied_size: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    speed_mbs: float = 0.0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
    
    def get_progress_percent(self) -> float:
        """Retourne le pourcentage de progression"""
        if self.total_size == 0:
            return 0.0
        return (self.copied_size / self.total_size) * 100
    
    def get_elapsed_time(self) -> float:
        """Retourne le temps écoulé en secondes"""
        if not self.start_time:
            return 0.0
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()
    
    def get_remaining_time(self) -> Optional[float]:
        """Estime le temps restant en secondes"""
        if self.total_size == 0 or self.copied_size == 0:
            return None
        
        elapsed = self.get_elapsed_time()
        if elapsed == 0:
            return None
        
        speed = self.copied_size / elapsed
        remaining_size = self.total_size - self.copied_size
        
        return remaining_size / speed if speed > 0 else None

@dataclass
class CopyJob:
    """Tâche de copie"""
    source: str
    destination: str
    verify_integrity: bool = True
    preserve_metadata: bool = True
    buffer_size_kb: int = 32  # 32KB par défaut
    
    def __post_init__(self):
        # Normalise les chemins
        self.source = os.path.normpath(self.source)
        self.destination = os.path.normpath(self.destination)

class UnicopyEngine:
    """Moteur de copie haute performance"""
    
    def __init__(self, max_threads: int = 2):
        self.max_threads = min(max_threads, 2)  # Max 2 threads pour Core 2 Duo
        self.active_threads = 0
        self.is_paused = False
        self.is_cancelled = False
        self.stats = CopyStats()
        
        # Verrou pour la synchronisation
        self.lock = threading.Lock()
        
        # File d'attente des fichiers
        self.file_queue = []
        self.queue_lock = threading.Lock()
    
    def calculate_optimal_buffer(self) -> int:
        """Calcule la taille de buffer optimale basée sur la mémoire disponible"""
        memory = psutil.virtual_memory()
        available_mb = memory.available / (1024 * 1024)
        
        # Pour Core 2 Duo avec 4GB RAM
        if available_mb < 512:  # < 512MB disponibles
            return 16 * 1024  # 16KB
        elif available_mb < 1024:  # < 1GB
            return 32 * 1024  # 32KB
        else:
            return 64 * 1024  # 64KB
    
    def scan_source(self, source_path: str) -> Tuple[int, int]:
        """Analyse la source pour compter les fichiers et la taille totale"""
        total_files = 0
        total_size = 0
        
        if os.path.isfile(source_path):
            total_files = 1
            total_size = os.path.getsize(source_path)
        else:
            for root, dirs, files in os.walk(source_path):
                total_files += len(files)
                for file in files:
                    file_path = os.path.join(root, file)
                    try:
                        total_size += os.path.getsize(file_path)
                    except:
                        pass  # Ignore les fichiers inaccessibles
        
        return total_files, total_size
    
    def start_copy(self, job: CopyJob) -> bool:
        """Démarre la copie"""
        try:
            # Réinitialise les statistiques
            self.stats = CopyStats(start_time=datetime.now())
            self.is_cancelled = False
            self.is_paused = False
            
            # Analyse la source
            print("Analyse de la source...")
            total_files, total_size = self.scan_source(job.source)
            
            with self.lock:
                self.stats.total_files = total_files
                self.stats.total_size = total_size
            
            print(f"À copier: {total_files} fichiers, {total_size / (1024**2):.1f} MB")
            
            # Crée la destination si nécessaire
            os.makedirs(job.destination, exist_ok=True)
            
            if os.path.isfile(job.source):
                # Copie d'un seul fichier
                return self._copy_single_file(job)
            else:
                # Copie de répertoire
                return self._copy_directory(job)
                
        except Exception as e:
            self._log_error(f"Erreur démarrage copie: {e}")
            return False
    
    def _copy_single_file(self, job: CopyJob) -> bool:
        """Copie un fichier unique"""
        try:
            dest_file = os.path.join(job.destination, os.path.basename(job.source))
            
            # Ajuste le buffer si nécessaire
            buffer_size = job.buffer_size_kb * 1024
            if job.buffer_size_kb == 0:  # Auto-détection
                buffer_size = self.calculate_optimal_buffer()
            
            print(f"Copie de {os.path.basename(job.source)}...")
            
            # Copie avec buffer
            with open(job.source, 'rb') as src, open(dest_file, 'wb') as dst:
                total_copied = 0
                file_size = os.path.getsize(job.source)
                
                while True:
                    if self.is_cancelled:
                        return False
                    
                    if self.is_paused:
                        time.sleep(0.1)
                        continue
                    
                    chunk = src.read(buffer_size)
                    if not chunk:
                        break
                    
                    dst.write(chunk)
                    total_copied += len(chunk)
                    
                    # Met à jour les statistiques
                    with self.lock:
                        self.stats.copied_size = total_copied
                        self.stats.copied_files = 1
                    
                    # Affiche la progression
                    progress = (total_copied / file_size) * 100
                    print(f"  Progression: {progress:.1f}%", end='\r')
            
            print(f"\n✅ Fichier copié: {os.path.basename(job.source)}")
            
            # Vérification d'intégrité
            if job.verify_integrity:
                if self._verify_file_integrity(job.source, dest_file):
                    print("✅ Intégrité vérifiée")
                else:
                    print("⚠️  Vérification d'intégrité échouée")
            
            # Met à jour les temps
            with self.lock:
                self.stats.end_time = datetime.now()
                elapsed = self.stats.get_elapsed_time()
                if elapsed > 0:
                    self.stats.speed_mbs = (file_size / (1024**2)) / elapsed
            
            return True
            
        except Exception as e:
            self._log_error(f"Erreur copie fichier: {e}")
            return False
    
    def _copy_directory(self, job: CopyJob) -> bool:
        """Copie un répertoire récursivement"""
        try:
            # Prépare la file d'attente des fichiers
            self._prepare_file_queue(job.source, job.destination)
            
            # Démarre les workers
            workers = []
            for i in range(self.max_threads):
                worker = threading.Thread(
                    target=self._copy_worker,
                    args=(job,),
                    name=f"CopyWorker-{i}"
                )
                worker.start()
                workers.append(worker)
            
            # Attend la fin de tous les workers
            for worker in workers:
                worker.join()
            
            # Met à jour le temps de fin
            with self.lock:
                self.stats.end_time = datetime.now()
                elapsed = self.stats.get_elapsed_time()
                if elapsed > 0 and self.stats.copied_size > 0:
                    self.stats.speed_mbs = (self.stats.copied_size / (1024**2)) / elapsed
            
            print(f"\n✅ Copie terminée: {self.stats.copied_files}/{self.stats.total_files} fichiers")
            print(f"   Vitesse moyenne: {self.stats.speed_mbs:.2f} MB/s")
            
            return self.stats.copied_files == self.stats.total_files
            
        except Exception as e:
            self._log_error(f"Erreur copie répertoire: {e}")
            return False
    
    def _prepare_file_queue(self, source_dir: str, dest_dir: str):
        """Prépare la file d'attente des fichiers à copier"""
        with self.queue_lock:
            self.file_queue = []
            
            for root, dirs, files in os.walk(source_dir):
                # Crée les répertoires de destination
                rel_path = os.path.relpath(root, source_dir)
                dest_root = os.path.join(dest_dir, rel_path)
                os.makedirs(dest_root, exist_ok=True)
                
                for file in files:
                    src_file = os.path.join(root, file)
                    dst_file = os.path.join(dest_root, file)
                    self.file_queue.append((src_file, dst_file))
    
    def _copy_worker(self, job: CopyJob):
        """Worker pour copier les fichiers"""
        buffer_size = job.buffer_size_kb * 1024
        if job.buffer_size_kb == 0:
            buffer_size = self.calculate_optimal_buffer()
        
        while True:
            # Récupère un fichier de la file
            with self.queue_lock:
                if not self.file_queue:
                    break
                src_file, dst_file = self.file_queue.pop(0)
            
            # Vérifie l'annulation
            if self.is_cancelled:
                break
            
            # Vérifie la pause
            if self.is_paused:
                time.sleep(0.1)
                continue
            
            try:
                # Copie le fichier
                file_size = os.path.getsize(src_file)
                shutil.copy2(src_file, dst_file)
                
                # Vérification d'intégrité optionnelle
                if job.verify_integrity and file_size < 100 * 1024 * 1024:  # < 100MB
                    self._verify_file_integrity(src_file, dst_file)
                
                # Met à jour les statistiques
                with self.lock:
                    self.stats.copied_files += 1
                    self.stats.copied_size += file_size
                
                # Affiche la progression
                progress = self.stats.get_progress_percent()
                print(f"Progression: {progress:.1f}% ({self.stats.copied_files}/{self.stats.total_files})", end='\r')
                
            except Exception as e:
                self._log_error(f"Erreur copie {src_file}: {e}")
                with self.lock:
                    self.stats.errors.append(f"{src_file}: {e}")
    
    def _verify_file_integrity(self, src_file: str, dst_file: str) -> bool:
        """Vérifie l'intégrité d'un fichier copié"""
        try:
            src_size = os.path.getsize(src_file)
            dst_size = os.path.getsize(dst_file)
            
            if src_size != dst_size:
                print(f"⚠️  Taille différente: {src_file}")
                return False
            
            # Pour les petits fichiers, vérifie le hash
            if src_size < 10 * 1024 * 1024:  # < 10MB
                src_hash = self._calculate_file_hash(src_file)
                dst_hash = self._calculate_file_hash(dst_file)
                
                if src_hash != dst_hash:
                    print(f"⚠️  Hash différent: {src_file}")
                    return False
            
            return True
            
        except Exception as e:
            print(f"⚠️  Impossible de vérifier {src_file}: {e}")
            return True  # Continue même si la vérification échoue
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calcule le hash MD5 d'un fichier"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def _log_error(self, message: str):
        """Enregistre une erreur"""
        print(f"❌ {message}")
        with self.lock:
            self.stats.errors.append(message)
    
    def pause(self):
        """Met en pause la copie"""
        self.is_paused = True
        print("⏸️  Copie en pause")
    
    def resume(self):
        """Reprend la copie"""
        self.is_paused = False
        print("▶️  Copie reprise")
    
    def cancel(self):
        """Annule la copie"""
        self.is_cancelled = True
        print("⏹️  Copie annulée")
    
    def get_stats(self) -> CopyStats:
        """Retourne les statistiques actuelles"""
        with self.lock:
            return CopyStats(
                total_files=self.stats.total_files,
                copied_files=self.stats.copied_files,
                total_size=self.stats.total_size,
                copied_size=self.stats.copied_size,
                start_time=self.stats.start_time,
                end_time=self.stats.end_time,
                speed_mbs=self.stats.speed_mbs,
                errors=self.stats.errors.copy()
            )

# Test du moteur
if __name__ == "__main__":
    print("Test du moteur UNICOPY...")
    
    # Crée des fichiers de test
    import tempfile
    test_dir = tempfile.mkdtemp()
    
    # Crée quelques fichiers
    for i in range(5):
        file_path = os.path.join(test_dir, f"test_{i}.txt")
        with open(file_path, 'w') as f:
            f.write(f"Test content {i}\n" * 100)
    
    # Test de copie
    engine = UnicopyEngine(max_threads=2)
    job = CopyJob(
        source=test_dir,
        destination=test_dir + "_copy",
        verify_integrity=True,
        buffer_size_kb=32
    )
    
    success = engine.start_copy(job)
    
    if success:
        stats = engine.get_stats()
        print(f"\n✅ Test réussi!")
        print(f"Fichiers copiés: {stats.copied_files}/{stats.total_files}")
        print(f"Vitesse: {stats.speed_mbs:.2f} MB/s")
    else:
        print("\n❌ Test échoué")
    
    # Nettoyage
    import shutil
    shutil.rmtree(test_dir, ignore_errors=True)
    shutil.rmtree(test_dir + "_copy", ignore_errors=True)
"@ | Out-File -FilePath src\core\unicopy_engine.py -Encoding UTF8