
# Lunaris

## 📌 Descrição

**Lunaris** é um protótipo de sistema de monitoramento inteligente para pets, focado na detecção, rastreamento e interpretação de interações de gatos com objetos em vídeo. O projeto combina **visão computacional, backend assíncrono e persistência de dados** para análise em tempo real, transformando simples detecções em eventos significativos, como comer, beber ou utilizar a caixa de areia.

---

## ⚙️ Funcionalidades

- Captura de vídeo via câmeras IP com protocolo RTSP  
- Detecção e classificação de gatos e objetos com modelos YOLO treinados  
- Interpretação de ações baseada em análise espacial e temporal  
- Streaming de vídeo processado em tempo real via WebSocket  
- Persistência de eventos em banco de dados PostgreSQL  
- Interface web simples para visualização de streaming e histórico de ações  

---

## 🧠 Modelos de Visão Computacional

O Lunaris Vision utiliza dois modelos YOLO integrados de forma sequencial:

- **Detecção de objetos**  
  - Classes: `cat`, `bowl`, `sandbox`  
  - Bounding boxes para localização exata  
  - Dataset próprio com 7.162 imagens + data augmentation (mosaicos, rotações, ajustes de cor)  

- **Classificação de entidades**  
  - Classes detalhadas: `Kovu`, `Simba`, `Food Bowl`, `Water Bowl`  
  - Recebe regiões detectadas pelo modelo de detecção para atribuição específica  
  - Permite análises individuais e categorização de objetos  

**Integração sequencial:** o detector identifica objetos, o classificador refina a informação, permitindo interpretação contextual de ações.  

**Performance aproximada:** mAP50 ~0.95, recall ~0.90  

---

## 🏗 Arquitetura do Sistema

1. **Câmera IP + RTSP:** captura contínua de frames em tempo real.  
2. **Backend Python + FastAPI:** processa frames, integra modelos de IA, interpreta ações e envia resultados via WebSocket.  
3. **Algoritmo de interpretação:** transforma detecções em eventos significativos usando análise espacial e temporal.  
4. **Banco de dados PostgreSQL + SQLAlchemy:** persiste usuários, pets, ações e histórico de eventos.  
5. **Frontend web:** interface simples em HTML/CSS/JS ou React/Tailwind para streaming e visualização de histórico.  

---

## 🚀 Como usar

### 1. Clonar o repositório
```bash
git clone https://github.com/usuario/lunaris-vision.git
````

### 2. Configurar variáveis de ambiente

```bash
export DATABASE_URL=postgresql://user:senha@localhost/lunaris
export CAMERA_URL=rtsp://...
export USER_ID=seu_id
```

Ou utilize um arquivo `.env`.

### 3. Instalar dependências

```bash
pip install -r requirements.txt
```

### 4. Criar e popular o banco

```bash
python backend/database/create_tables.py
python backend/database/populate.py
```

### 5. Rodar o servidor

```bash
uvicorn main:app --reload
```

### 6. Acessar

Abra no navegador:

```
http://localhost:8000
```

---

## 🧰 Tecnologias utilizadas

* **Linguagens:** Python, HTML, CSS, JavaScript, React (opcional)
* **Frameworks:** FastAPI, TailwindCSS
* **Visão Computacional:** YOLOv8 (Ultralytics), OpenCV
* **Comunicação em tempo real:** WebSockets
* **Banco de dados:** PostgreSQL, SQLAlchemy

---

## 📈 Próximos passos / melhorias

* Expansão do dataset e classes adicionais para diferentes pets e objetos
* Interface mobile completa
* Alertas e notificações em tempo real
* Métricas detalhadas de comportamento para análise histórica
* Integração com múltiplas câmeras por usuário


