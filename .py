
# PIPELINE ETL PRONTO PARA ENTREGA


import pandas as pd
import requests
import openai
import time

# ---------- CONFIGURAÇÕES ----------
PLANILHA = "usuarios.xlsx"  # ou "usuarios.csv"
TOKEN_API = "SEU_TOKEN_API_AQUI"
OPENAI_KEY = "SUA_CHAVE_OPENAI"
API_BASE_URL = "https://api.santanderdevweek2023.com"
CSV_RESULTADO = "mensagens_enviadas.csv"

# Configurar OpenAI
openai.api_key = OPENAI_KEY

# ---------- 1. EXTRAÇÃO ----------
def extrair_ids_planilha(planilha):
    df = pd.read_excel(planilha)
    return df["id"].tolist()  # ajustar nome da coluna se necessário

def obter_dados_usuario(user_id):
    url = f"{API_BASE_URL}/usuarios/{user_id}"
    headers = {"Authorization": f"Bearer {TOKEN_API}"}
    try:
        resposta = requests.get(url, headers=headers, timeout=10)
        resposta.raise_for_status()
        return resposta.json()
    except requests.RequestException as e:
        print(f"Erro ao obter dados do usuário {user_id}: {e}")
        return None

# ---------- 2. TRANSFORMAÇÃO ----------
def gerar_mensagem_marketing(nome_usuario):
    prompt = f"Crie uma mensagem de marketing personalizada e simpática para o usuário {nome_usuario}."
    try:
        resposta = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=50
        )
        mensagem = resposta['choices'][0]['message']['content'].strip()
        return mensagem
    except Exception as e:
        print(f"Erro ao gerar mensagem para {nome_usuario}: {e}")
        return "Mensagem não gerada"

# ---------- 3. CARREGAMENTO ----------
def enviar_mensagem_api(usuario):
    url = f"{API_BASE_URL}/mensagens"
    headers = {"Authorization": f"Bearer {TOKEN_API}", "Content-Type": "application/json"}
    payload = {"id_usuario": usuario["id"], "mensagem": usuario["mensagem_marketing"]}
    try:
        resposta = requests.post(url, headers=headers, json=payload, timeout=10)
        resposta.raise_for_status()
        print(f"✅ Mensagem enviada para {usuario['nome']}")
        return True
    except requests.RequestException as e:
        print(f"❌ Erro ao enviar mensagem para {usuario['nome']}: {e}")
        return False

# ---------- EXECUÇÃO DO PIPELINE ----------
def main():
    print("Iniciando pipeline ETL...")

    # EXTRAÇÃO
    ids = extrair_ids_planilha(PLANILHA)
    dados_usuarios = []
    for uid in ids:
        dados = obter_dados_usuario(uid)
        if dados:
            dados_usuarios.append(dados)
        time.sleep(0.2)  # evitar sobrecarga da API

    # TRANSFORMAÇÃO
    for usuario in dados_usuarios:
        usuario["mensagem_marketing"] = gerar_mensagem_marketing(usuario.get("nome", "Usuário"))
        time.sleep(0.2)  # evitar limite de requisições OpenAI

    # CARREGAMENTO
    resultados = []
    for usuario in dados_usuarios:
        sucesso = enviar_mensagem_api(usuario)
        resultados.append({
            "id": usuario["id"],
            "nome": usuario.get("nome"),
            "mensagem": usuario.get("mensagem_marketing"),
            "enviada": sucesso
        })
        time.sleep(0.2)

    # SALVAR RESULTADOS
    df_resultado = pd.DataFrame(resultados)
    df_resultado.to_csv(CSV_RESULTADO, index=False)
    print(f"Pipeline finalizado. Resultados salvos em {CSV_RESULTADO}")

if __name__ == "__main__":
    main()
