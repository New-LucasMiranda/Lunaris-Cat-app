# Constantes globais de visão computacional

import cv2

# Cache
OBJECT_MOVEMENT_THRESHOLD = 0.02
OBJECT_RESTORE_TOLERANCE = 3.0
OBJECT_TTL = 10

# Detecção
DETECTION_CLASSES = ["cat", "bowl", "sandbox"]

# Classificação (ajustado ao seu treino)
CLASS_NAMES = ["Simba", "Kovu", "Water bowl", "Food bowl", "unknown"]

# Aparência
BOX_COLOR = (255, 0, 0)       # BGR
TEXT_COLOR = (255, 255, 255)  # BGR
FONT = cv2.FONT_HERSHEY_SIMPLEX
