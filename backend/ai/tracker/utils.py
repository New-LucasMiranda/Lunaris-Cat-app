from math import sqrt

def get_center(bbox):
    x1, y1, x2, y2 = bbox
    return (x1 + x2) / 2, (y1 + y2) / 2

def center_distance(bbox1, bbox2):
    x1_c = (bbox1[0] + bbox1[2]) / 2
    y1_c = (bbox1[1] + bbox1[3]) / 2
    x2_c = (bbox2[0] + bbox2[2]) / 2
    y2_c = (bbox2[1] + bbox2[3]) / 2
    return sqrt((x1_c - x2_c)**2 + (y1_c - y2_c)**2)

def calculate_stability_ratio(positions, bboxes):
    if len(positions) < 2:
        return 0.0
    total = 0
    for i in range(1, len(positions)):
        dx = positions[i][0] - positions[i-1][0]
        dy = positions[i][1] - positions[i-1][1]
        dist = sqrt(dx*dx + dy*dy)
        size = max(bboxes[i][2] - bboxes[i][0], bboxes[i][3] - bboxes[i][1])
        total += dist / size
    return total / (len(positions)-1)

def calculate_overlap(b1, b2):
     x1 = max(b1[0], b2[0])
     y1 = max(b1[1], b2[1])
     x2 = min(b1[2], b2[2])
     y2 = min(b1[3], b2[3])
     inter_area = max(0, x2 - x1) * max(0, y2 - y1)
     if inter_area == 0:
          return 0
     area1 = (b1[2]-b1[0])*(b1[3]-b1[1])
     return inter_area / area1    

from datetime import datetime, timezone

def now_ts_str():
    """Retorna timestamp no formato MM-DD HH:MM:SS UTC"""
    return datetime.now(timezone.utc).strftime("%m-%d %H:%M:%S UTC")