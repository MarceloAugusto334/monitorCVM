# Monitor CVM

Sistema para extrair diretores de administradoras de fundos da CVM e buscar seus perfis no Twitter.

## Como rodar

```bash
# 1. Criar e ativar ambiente virtual
python -m venv .venv
source .venv/bin/activate

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Criar arquivo .env com seu token do Twitter
echo "TWITTER_AUTH_TOKEN=seu_token_aqui" > .env

# 4. Rodar o monitor
python src/monitor.py
