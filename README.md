# Lunaris Vision

## 📌 Descrição

**Lunaris Vision** é um protótipo funcional de um sistema de monitoramento inteligente para pets, focado na detecção de gatos e objetos em vídeo.

O projeto utiliza visão computacional com YOLO, backend em FastAPI e banco de dados SQL para registrar eventos, além de transmitir frames anotados em tempo real para uma interface web.

---

## ⚙️ Funcionalidades

* Captura de vídeo via câmera (RTSP)
* Detecção e classificação de gatos e objetos com YOLO
* Rastreamento de interações (overlap entre gato e objeto)
* Streaming em tempo real via WebSocket
* Registro de eventos em banco SQL
* Visualização em interface web simples

---

## 🚀 Como usar

### 1. Clonar o repositório

```bash
git clone https://github.com/usuario/lunaris-vision.git
```

### 2. Configurar variáveis de ambiente

Defina as variáveis necessárias:

```bash
export DATABASE_URL=postgresql://user:senha@localhost/lunaris
export CAMERA_URL=rtsp://...
export USER_ID=seu_id
```

Ou utilize um arquivo `.env`.

---

### 3. Instalar dependências

```bash
pip install -r requirements.txt
```

---

### 4. Criar e popular o banco

```bash
python backend/database/create_tables.py
python backend/database/populate.py
```

---

### 5. Rodar o servidor

```bash
uvicorn main:app --reload
```

---

### 6. Acessar

Abra no navegador:

```
http://localhost:8000
```

---

## 🧰 Tecnologias utilizadas

* Python
* FastAPI
* YOLO (Ultralytics)
* OpenCV
* WebSockets
* PostgreSQL
* HTML, CSS, JavaScript
