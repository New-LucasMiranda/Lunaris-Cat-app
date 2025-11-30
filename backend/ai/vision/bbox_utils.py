import numpy as np

def choose_and_convert_bbox(raw_bbox, w_frame, h_frame, normalized=False):
    """
    Converte raw_bbox para coordenadas inteiras dentro dos limites da imagem.
    - raw_bbox: (x1, y1, x2, y2) floats
    - normalized: se True interpreta valores em [0,1] e multiplica por w_frame/h_frame
    """
    x1, y1, x2, y2 = map(float, raw_bbox)

    if normalized:
        x1 *= w_frame
        x2 *= w_frame
        y1 *= h_frame
        y2 *= h_frame

    # Clamp em faixa válida
    x1 = int(np.clip(x1, 0, w_frame - 1))
    x2 = int(np.clip(x2, 0, w_frame - 1))
    y1 = int(np.clip(y1, 0, h_frame - 1))
    y2 = int(np.clip(y2, 0, h_frame - 1))

    # Garante ordem correta
    x1, x2 = sorted([x1, x2])
    y1, y2 = sorted([y1, y2])

    return (x1, y1, x2, y2)
