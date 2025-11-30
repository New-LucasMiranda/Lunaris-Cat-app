import cv2
import numpy as np
from backend.ai.vision.constants import FONT

# Mapeamento de cores por classe/final_label
CLASS_COLORS = {}

def get_color_for_label(label):
    """
    Retorna uma cor consistente para cada label.
    Gera cor determinística baseada no hash do label.
    """
    if label not in CLASS_COLORS:
        np.random.seed(abs(hash(label)) % (2**32))
        CLASS_COLORS[label] = tuple(int(c) for c in np.random.randint(0, 255, 3))
    return CLASS_COLORS[label]


def draw_detections(handler, frame, detections):
    """
    Desenha bounding boxes e labels.
    Prioriza:
        final_label  >  identity  >  label (detecção)
    Usa cores únicas por final_label (ex: cat - Simba).
    """
    if not detections:
        return frame

    annotated = frame.copy()

    for det in detections:
        x1, y1, x2, y2 = det["bbox"]

        # Seleção de label correta (ordem de prioridade)
        label = (
            det.get("final_label") or
            det.get("identity") or
            det.get("label") or
            "unknown"
        )

        conf = float(det.get("confidence", 0.0))
        text = f"{label} ({conf:.2f})"

        # Cor consistente por label final
        color = get_color_for_label(label)

        # Caixa
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 3)

        # Texto
        font_scale = 1.0
        thickness = 2
        (tw, th), _ = cv2.getTextSize(text, FONT, font_scale, thickness)

        text_x1 = max(0, x1)
        text_y1 = max(0, y1 - th - 6)

        # Fundo do texto (melhor legibilidade)
        cv2.rectangle(
            annotated,
            (text_x1, text_y1),
            (text_x1 + tw + 6, text_y1 + th + 4),
            color,
            -1
        )

        # Contorno preto
        cv2.putText(
            annotated, text,
            (text_x1 + 3, text_y1 + th),
            FONT, font_scale,
            (0, 0, 0),
            thickness + 1,
            cv2.LINE_AA
        )

        # Texto branco
        cv2.putText(
            annotated, text,
            (text_x1 + 3, text_y1 + th),
            FONT, font_scale,
            (255, 255, 255),
            thickness,
            cv2.LINE_AA
        )

    return annotated
