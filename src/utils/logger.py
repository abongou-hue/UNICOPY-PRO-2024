@"
"""
Système de logging avancé pour UNICOPY-PRO
"""

import logging
import logging.handlers
import os
from datetime import datetime

class UnicopyLogger:
    """Logger personnalisé pour UNICOPY-PRO"""
    
    def __init__(self, app_name="UNICOPY-PRO", log_level=logging.INFO):
        self.app_name = app_name
        self.log_level = log_level
        self.logger = None
        self.performance_logger = None
        
        self.setup_logging()
    
    def setup_logging(self):
        """Configure le système de logging"""
        # Crée le dossier logs s'il n'existe pas
        if not os.path.exists('logs'):
            os.makedirs('logs')
        
        # Configure le logger principal
        self.logger = logging.getLogger(self.app_name)
        self.logger.setLevel(self.log_level)
        
        # Formatter personnalisé
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Handler fichier avec rotation
        log_file = os.path.join('logs', f'{self.app_name.lower()}_{datetime.now():%Y%m%d}.log')
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setFormatter(formatter)
        
        # Handler console
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        
        # Ajoute les handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # Crée un logger séparé pour les performances
        self.performance_logger = logging.getLogger(f'{self.app_name}.Performance')
        perf_file = os.path.join('logs', f'performance_{datetime.now():%Y%m%d}.log')
        perf_handler = logging.FileHandler(perf_file, encoding='utf-8')
        perf_handler.setFormatter(formatter)
        self.performance_logger.addHandler(perf_handler)
        
        # Message de démarrage
        self.logger.info("=" * 50)
        self.logger.info(f"{self.app_name} - Démarrage")
        self.logger.info("=" * 50)
    
    def info(self, message: str):
        """Log un message d'information"""
        if self.logger:
            self.logger.info(message)
    
    def warning(self, message: str):
        """Log un avertissement"""
        if self.logger:
            self.logger.warning(message)
    
    def error(self, message: str, exc_info=False):
        """Log une erreur"""
        if self.logger:
            self.logger.error(message, exc_info=exc_info)
    
    def critical(self, message: str):
        """Log une erreur critique"""
        if self.logger:
            self.logger.critical(message)
    
    def debug(self, message: str):
        """Log un message de debug"""
        if self.logger:
            self.logger.debug(message)
    
    def log_performance(self, operation: str, duration: float, size: int = 0):
        """Log une mesure de performance"""
        if self.performance_logger:
            speed = size / duration if duration > 0 and size > 0 else 0
            message = f"PERF: {operation} - Durée: {duration:.2f}s"
            if size > 0:
                message += f" - Taille: {size / (1024*1024):.2f}MB - Vitesse: {speed / (1024*1024):.2f}MB/s"
            self.performance_logger.info(message)
    
    def get_log_file_path(self) -> str:
        """Retourne le chemin du fichier de log actuel"""
        return os.path.join('logs', f'{self.app_name.lower()}_{datetime.now():%Y%m%d}.log')

# Instance globale pour une utilisation facile
logger = UnicopyLogger()

# Test du logger
if __name__ == "__main__":
    print("Test du système de logging...")
    
    logger.info("Test message d'information")
    logger.warning("Test avertissement")
    logger.error("Test erreur")
    
    # Test performance
    import time
    start = time.time()
    time.sleep(0.5)
    logger.log_performance("Test opération", time.time() - start, 1024 * 1024)
    
    print(f"Logs enregistrés dans: {logger.get_log_file_path()}")
"@ | Out-File -FilePath src\utils\logger.py -Encoding UTF8