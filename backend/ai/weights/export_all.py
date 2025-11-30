import os
from ultralytics import YOLO

WEIGHTS_DIR = "backend/ai/weights"

# --------------------------------------------------
# Funções informativas
# --------------------------------------------------

def describe_detection(model):
    names = model.names
    nc = len(names)
    print("\n📦 Modelo de DETECÇÃO identificado")
    print(f" • Classes ({nc}): {names}")
    print(" • Saída ONNX esperada:")
    print(f"   (1, N, {5 + nc})")

def describe_classification(model):
    names = model.names
    nc = len(names)
    print("\n🎨 Modelo de CLASSIFICAÇÃO identificado")
    print(f" • Classes ({nc}): {names}")
    print(" • Saída ONNX esperada:")
    print(f"   (1, {nc})")

# --------------------------------------------------
# Exportações ONNX
# --------------------------------------------------

def export_onnx(model, base_path, tag):
    """Exporta ONNX padrão ou DirectML"""
    out = base_path.replace(".pt", f"_{tag}.onnx")

    imgsz = model.overrides.get("imgsz", 640)
    if isinstance(imgsz, int):
        imgsz = (imgsz, imgsz)

    try:
        onnx_path = model.export(
            format="onnx",
            opset=12,
            simplify=False,  # desativa simplify para evitar IndexError
            imgsz=imgsz,
            half=False
        )

        if os.path.exists(onnx_path):
            os.rename(onnx_path, out)

        print(f"✅ ONNX ({tag}) salvo em: {out}")
    except Exception as e:
        print(f"❌ Erro ONNX ({tag}): {e}")

# --------------------------------------------------
# Exportação OpenVINO IR
# --------------------------------------------------

def export_openvino(model, base_path):
    print("\n📤 Exportando OpenVINO IR...")

    imgsz = model.overrides.get("imgsz", 640)
    if isinstance(imgsz, int):
        imgsz = (imgsz, imgsz)

    try:
        ir_path = model.export(
            format="openvino",
            half=False,
            imgsz=imgsz
        )
        print(f"✅ OpenVINO salvo em: {ir_path}")
    except Exception as e:
        print("❌ Erro ao exportar OpenVINO:", e)

# --------------------------------------------------
# Processo principal de exportação
# --------------------------------------------------

def export_model(full_path):
    print("\n======================================")
    print(f"🔍 Carregando modelo: {full_path}")

    model = YOLO(full_path)

    # Descrição
    if model.task == "detect":
        describe_detection(model)
    elif model.task == "classify":
        describe_classification(model)
    else:
        print("⚠ Tipo não suportado:", model.task)
        return

    # Exportações ONNX
    export_onnx(model, full_path, "onnx")           # ONNX padrão
    export_onnx(model, full_path, "onnx_directml") # ONNX DirectML

    # Exportação OpenVINO IR
    export_openvino(model, full_path)

    print("======================================\n")

# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():
    print("🚀 Iniciando exportação...\n")

    for f in os.listdir(WEIGHTS_DIR):
        if f.endswith(".pt"):
            full = os.path.join(WEIGHTS_DIR, f)
            export_model(full)

    print("🏁 Finalizado!\n")

if __name__ == "__main__":
    main()
