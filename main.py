"""
UNICOPY-PRO 2024 - Point d'entrée principal
Application de copie optimisée pour Windows 10 Core 2 Duo
"""
import sys
import os
import traceback
from datetime import datetime

def setup_logging():
    """Configure le système de logging basique"""
    import logging
    
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(f'logs/unicopy_{datetime.now():%Y%m%d}.log'),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger('UNICOPY-PRO')

def check_requirements():
    """Vérifie les prérequis système"""
    import platform
    import psutil
    
    print("=" * 60)
    print("VÉRIFICATION DU SYSTÈME UNICOPY-PRO 2024")
    print("=" * 60)
    
    windows_version = platform.version()
    print(f"Windows Version: {windows_version}")
    
    if int(windows_version.split('.')[0]) < 10:
        print("Attention: Windows 10 ou supérieur recommandé")
    
    memory = psutil.virtual_memory()
    memory_gb = memory.total / (1024**3)
    print(f"Mémoire RAM: {memory_gb:.1f} GB")
    
    if memory_gb < 2:
        print("Attention: 2 GB RAM minimum requis")
    elif memory_gb < 4:
        print("Recommandation: 4 GB RAM pour de meilleures performances")
    
    try:
        disk = psutil.disk_usage('C:\\')
        disk_free_gb = disk.free / (1024**3)
        print(f"Espace disque libre (C:): {disk_free_gb:.1f} GB")
        
        if disk_free_gb < 1:
            print("Erreur: Moins de 1 GB d'espace libre")
            return False
    except:
        print("Impossible de vérifier l'espace disque")
    
    print("=" * 60)
    return True

def main():
    """Fonction principale"""
    logger = setup_logging()
    
    try:
        logger.info("=" * 50)
        logger.info("Démarrage de UNICOPY-PRO 2024")
        logger.info("=" * 50)
        
        if not check_requirements():
            logger.error("Prérequis système non satisfaits")
            input("Appuyez sur Entrée pour quitter...")
            return 1
        
        try:
            from src.ui.main_window import UnicopyMainWindow
        except ImportError as e:
            logger.error(f"Impossible d'importer l'interface: {e}")
            print("\nInterface utilisateur non disponible")
            print("Veuillez d'abord créer le fichier src/ui/main_window.py")
            input("\nAppuyez sur Entrée pour quitter...")
            return 1
        
        logger.info("Lancement de l'interface utilisateur...")
        app = UnicopyMainWindow()
        app.run()
        
        logger.info("Arrêt normal de UNICOPY-PRO")
        return 0
        
    except KeyboardInterrupt:
        logger.info("Application interrompue par l'utilisateur")
        return 0
        
    except Exception as e:
        logger.error(f"Erreur fatale: {e}")
        logger.error(traceback.format_exc())
        
        print(f"\nErreur critique: {e}")
        print("Consultez le fichier logs/unicopy_*.log pour plus de détails")
        input("\nAppuyez sur Entrée pour quitter...")
        
        return 1

if __name__ == "__main__":
    sys.exit(main())