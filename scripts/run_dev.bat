@echo off
REM ==============================================
REM Lunaris - Script de Desenvolvimento Enxuto (Windows CMD)
REM ==============================================

REM 1. Cria ambiente virtual se não existir
if not exist "venv" (
    echo Criando ambiente virtual...
    python -m venv venv
    echo Ambiente virtual criado.
) else (
    echo Ambiente virtual ja existe.
)

REM 2. Ativa ambiente virtual
call venv\Scripts\activate

REM 3. Confirma versão do Python
python --version

REM 4. Atualiza pip e instala dependências
echo Atualizando pip e instalando dependencias...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo Ambiente preparado e dependencias instaladas.
echo Pronto para rodar o app.
